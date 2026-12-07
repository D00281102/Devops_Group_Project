import json
import os
import queue
import time
import uuid

import paho.mqtt.client as mqtt
import psycopg
import requests


CONTROL_DB_NAME = "control_settings_db"
CONTROL_DB_HOST = os.getenv("CONTROL_DB_HOST")
CONTROL_DB_PORT = os.getenv("CONTROL_DB_PORT")
CONTROL_DB_USER = os.getenv("CONTROL_DB_USER")
CONTROL_DB_PASSWORD = os.getenv("CONTROL_DB_PASSWORD")
CONNECT_URL = "http://kafka-connect:8083"
CONNECTOR_CONFIG_PATH = "/tmp/connector-config.json"
WAIT_SECONDS = 90


def require_test_database():
    if (
        CONTROL_DB_HOST != "control-db"
        or CONTROL_DB_PORT != "5432"
        or os.getenv("CONTROL_DB_NAME") != CONTROL_DB_NAME
    ):
        raise RuntimeError(
            "Refusing system acceptance setup unless the control database "
            "is the isolated Compose database."
        )

    missing_settings = [
        setting
        for setting, value in (
            ("CONTROL_DB_USER", CONTROL_DB_USER),
            ("CONTROL_DB_PASSWORD", CONTROL_DB_PASSWORD),
        )
        if not value
    ]
    if missing_settings:
        raise RuntimeError(
            "Missing system acceptance database settings: "
            + ", ".join(missing_settings)
        )


def seed_test_building():
    suffix = uuid.uuid4().hex[:10]
    device_id = f"acceptance-device-{suffix}"

    with psycopg.connect(
        host=CONTROL_DB_HOST,
        port=CONTROL_DB_PORT,
        dbname=CONTROL_DB_NAME,
        user=CONTROL_DB_USER,
        password=CONTROL_DB_PASSWORD,
        connect_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING user_id
                """,
                (
                    "System Acceptance User",
                    f"system-acceptance-{suffix}@example.test",
                    "not-a-real-password-hash",
                ),
            )
            user_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO buildings
                    (building_name, building_code, created_by)
                VALUES (%s, %s, %s)
                RETURNING building_id
                """,
                (f"Acceptance Building {suffix}", f"ACC-{suffix}", user_id),
            )
            building_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO building_members
                    (user_id, building_id, role, status)
                VALUES (%s, %s, 'admin', 'approved')
                """,
                (user_id, building_id),
            )
            cursor.execute(
                """
                INSERT INTO building_devices (device_id, building_id)
                VALUES (%s, %s)
                """,
                (device_id, building_id),
            )
            cursor.execute(
                """
                INSERT INTO control_settings (
                    temperature_threshold,
                    humidity_threshold,
                    light_enabled,
                    building_id
                )
                VALUES (25, 70, TRUE, %s)
                """,
                (building_id,),
            )

    print("PASS: Seeded an isolated building, device, and control settings.")
    return building_id, device_id


def wait_for_connect():
    deadline = time.monotonic() + WAIT_SECONDS
    last_error = None

    while time.monotonic() < deadline:
        try:
            response = requests.get(
                f"{CONNECT_URL}/connectors", timeout=5
            )
        except requests.RequestException as error:
            last_error = error
        else:
            if response.status_code == 200:
                return
            last_error = RuntimeError(
                f"Kafka Connect returned HTTP {response.status_code}"
            )

        time.sleep(2)

    raise RuntimeError(
        f"Kafka Connect did not become ready: {last_error}"
    ) from last_error


def register_mqtt_connector():
    with open(CONNECTOR_CONFIG_PATH, encoding="utf-8") as config_file:
        connector = json.load(config_file)

    connector_name = connector["name"]
    response = requests.get(f"{CONNECT_URL}/connectors", timeout=10)
    response.raise_for_status()

    if connector_name not in response.json():
        response = requests.post(
            f"{CONNECT_URL}/connectors",
            json=connector,
            timeout=10,
        )
        response.raise_for_status()

    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        response = requests.get(
            f"{CONNECT_URL}/connectors/{connector_name}/status",
            timeout=5,
        )
        if response.status_code == 200:
            status = response.json()
            if (
                status.get("connector", {}).get("state") == "RUNNING"
                and status.get("tasks")
                and all(task.get("state") == "RUNNING" for task in status["tasks"])
            ):
                print("PASS: MQTT source connector and task are running.")
                return

        time.sleep(2)

    raise RuntimeError(
        f"Kafka Connect connector {connector_name!r} did not become RUNNING."
    )


def wait_for_telemetry(device_id, timestamp):
    deadline = time.monotonic() + WAIT_SECONDS

    while time.monotonic() < deadline:
        with psycopg.connect(
            host=CONTROL_DB_HOST,
            port=CONTROL_DB_PORT,
            dbname=CONTROL_DB_NAME,
            user=CONTROL_DB_USER,
            password=CONTROL_DB_PASSWORD,
            connect_timeout=5,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT building_id
                    FROM iot_telemetry_data
                    WHERE device = %s AND ts = %s
                    """,
                    (device_id, timestamp),
                )
                row = cursor.fetchone()

        if row is not None:
            print("PASS: Sensor telemetry reached PostgreSQL.")
            return row[0]

        time.sleep(2)

    raise RuntimeError(
        "Timed out waiting for the test sensor message in PostgreSQL."
    )


def run_sensor_to_actuator_test(building_id, device_id):
    command_topic = f"buildings/{building_id}/actuators/commands"
    commands = queue.Queue()
    connected = queue.Queue(maxsize=1)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            client.subscribe(command_topic, qos=1)
            connected.put(True)
        else:
            connected.put(RuntimeError(f"MQTT connection failed: {reason_code}"))

    def on_message(client, userdata, message):
        commands.put(
            (message.topic, json.loads(message.payload.decode("utf-8")))
        )

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect("mosquitto", 1883, 60)
        client.loop_start()

        try:
            connection_result = connected.get(timeout=15)
        except queue.Empty as error:
            raise RuntimeError("Timed out connecting the MQTT acceptance client.") from error
        if isinstance(connection_result, Exception):
            raise connection_result

        time.sleep(1)
        timestamp = time.time()
        payload = {
            "ts": timestamp,
            "device": device_id,
            "building_id": building_id,
            "co": 0.004,
            "humidity": 80,
            "light": True,
            "lpg": 0.007,
            "motion": False,
            "smoke": 0.02,
            "temp": 30,
        }

        published = client.publish(
            "sensors/telemetry",
            json.dumps(payload),
            qos=1,
        )
        published.wait_for_publish(timeout=10)
        if not published.is_published():
            raise RuntimeError("MQTT did not acknowledge the sensor message.")

        persisted_building_id = wait_for_telemetry(device_id, timestamp)
        if persisted_building_id != building_id:
            raise AssertionError(
                "Persisted telemetry was associated with the wrong building."
            )

        deadline = time.monotonic() + WAIT_SECONDS
        while time.monotonic() < deadline:
            try:
                topic, command = commands.get(timeout=2)
            except queue.Empty:
                continue

            if (
                topic == command_topic
                and command.get("building_id") == building_id
                and command.get("actuator") == "fan"
                and command.get("action") == "ON"
            ):
                print(
                    "PASS: Control Logic, Kafka bridge, and actuator MQTT "
                    "command completed end to end."
                )
                return

        raise RuntimeError(
            "Timed out waiting for the building-scoped actuator command."
        )
    finally:
        client.loop_stop()
        client.disconnect()


def main():
    require_test_database()
    building_id, device_id = seed_test_building()
    wait_for_connect()
    register_mqtt_connector()
    run_sensor_to_actuator_test(building_id, device_id)


if __name__ == "__main__":
    main()
