"""IoT control logic: building-aware sensor processing and Kafka commands."""

import json
import os

from kafka import KafkaConsumer, KafkaProducer
import paho.mqtt.client as mqtt

from api.db import get_connection, pool
from api.control_db import get_control_connection


MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
SENSOR_TOPIC = "sensors/telemetry"
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9093")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "sensor-telemetry")
KAFKA_GROUP_ID = "control-logic-consumer"
KAFKA_COMMAND_TOPIC = os.getenv("KAFKA_COMMAND_TOPIC", "actuator-commands")

_command_producer = None


def get_building_id(device_id):
    """Look up the building to which a registered sensor belongs."""
    if not device_id:
        return None

    with get_control_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT building_id FROM building_devices WHERE device_id = %s",
                (device_id,),
            )
            row = cur.fetchone()
    return row[0] if row is not None else None


def get_control_settings(building_id=None):
    """Get a building's settings, or legacy defaults for the global row."""
    with get_control_connection() as conn:
        with conn.cursor() as cur:
            if building_id is None:
                cur.execute(
                    """
                    SELECT temperature_threshold, humidity_threshold, light_enabled
                    FROM control_settings WHERE id = 1
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT temperature_threshold, humidity_threshold, light_enabled
                    FROM control_settings WHERE building_id = %s
                    """,
                    (building_id,),
                )
            row = cur.fetchone()

    if row is None:
        if building_id is not None:
            return None
        return {
            "temperature_threshold": 25,
            "humidity_threshold": 70,
            "light_enabled": True,
        }

    return {
        "temperature_threshold": row[0],
        "humidity_threshold": row[1],
        "light_enabled": row[2],
    }


def get_latest_sensor_data():
    """Read the most recent stored telemetry record."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT records, ts, device, co, humidity, light,
                       lpg, motion, smoke, temp
                FROM iot_telemetry_data
                ORDER BY records DESC LIMIT 1
                """
            )
            row = cur.fetchone()

    if row is None:
        return None

    keys = (
        "records", "ts", "device", "co", "humidity", "light",
        "lpg", "motion", "smoke", "temp",
    )
    return dict(zip(keys, row))


def evaluate_sensor_data(sensor_data, settings=None):
    """Produce commands based on a sensor reading and its building settings."""
    if settings is None:
        settings = {
            "temperature_threshold": 25,
            "humidity_threshold": 70,
            "light_enabled": True,
        }

    commands = []
    if (
        sensor_data.get("temp") is not None
        and sensor_data["temp"] >= settings["temperature_threshold"]
    ):
        commands.append({
            "actuator": "fan", "action": "ON",
            "reason": "High temperature detected",
        })

    if (
        sensor_data.get("humidity") is not None
        and sensor_data["humidity"] >= settings["humidity_threshold"]
    ):
        commands.append({
            "actuator": "dehumidifier", "action": "ON",
            "reason": "High humidity detected",
        })

    if settings["light_enabled"] and sensor_data.get("light") is True:
        commands.append({
            "actuator": "light", "action": "ON",
            "reason": "Light detected",
        })
    return commands


def get_command_producer():
    """Reuse a Kafka producer for actuator commands."""
    global _command_producer
    if _command_producer is None:
        _command_producer = KafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        )
    return _command_producer


def publish_actuator_command(client, command, building_id):
    """Send a building-specific command through Kafka."""
    payload = {**command, "building_id": building_id}
    get_command_producer().send(
        KAFKA_COMMAND_TOPIC,
        key=str(building_id).encode("utf-8"),
        value=payload,
    ).get(timeout=10)
    print(f"Published actuator command to Kafka: {KAFKA_COMMAND_TOPIC}")
    print(json.dumps(payload, indent=4))


def process_sensor_data(client, sensor_data):
    """Validate the device/building association and issue control commands."""
    if not isinstance(sensor_data, dict):
        print("Invalid telemetry object. Skipping control decisions.")
        return

    device_id = sensor_data.get("device")
    if not isinstance(device_id, str) or not device_id.strip():
        print("Invalid device ID. Skipping control decisions.")
        return

    building_id = get_building_id(device_id)
    if building_id is None:
        print("Unknown sensor device. Skipping control decisions.")
        return

    if "building_id" in sensor_data:
        supplied_id = sensor_data["building_id"]
        if type(supplied_id) is not int or supplied_id != building_id:
            print(
                f"Conflicting building ID: device={device_id}, "
                f"expected={building_id}, received={supplied_id}. "
                "Skipping control decisions."
            )
            return

    settings = get_control_settings(building_id)
    if settings is None:
        print(f"No control settings found for Building {building_id}. Skipping.")
        return

    commands = evaluate_sensor_data(sensor_data, settings)
    if not commands:
        print("Control decision: No action required")
        return

    print("Control decisions:")
    for command in commands:
        print(f"- {command['actuator'].upper()} {command['action']} - {command['reason']}")
        publish_actuator_command(client, command, building_id)


def process_database_data(client):
    """Optionally process the most recently stored sensor reading."""
    reading = get_latest_sensor_data()
    if reading is None:
        print("No sensor data found in database.")
        return
    print("Latest database sensor reading:")
    print(json.dumps(reading, indent=4, default=str))
    process_sensor_data(client, reading)


def on_connect(client, userdata, flags, reason_code, properties):
    """Optional MQTT input for environments that don't use Kafka telemetry."""
    if reason_code == 0:
        print(f"Connected to MQTT broker: {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(SENSOR_TOPIC)
        print(f"Subscribed to MQTT topic: {SENSOR_TOPIC}")
    else:
        print(f"MQTT connection failed: {reason_code}")


def on_message(client, userdata, message):
    """Handle a JSON sensor message received through MQTT or Kafka."""
    try:
        sensor_data = json.loads(message.payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        print("Error: Received message is not valid JSON.")
        return

    print("Sensor reading received:")
    print(json.dumps(sensor_data, indent=4))
    process_sensor_data(client, sensor_data)


def start_kafka_consumer(client):
    """Read Kafka telemetry and apply building-specific control decisions."""
    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=KAFKA_GROUP_ID,
        auto_offset_reset="latest",
        enable_auto_commit=True,
    )
    print(f"Listening for Kafka telemetry on: {KAFKA_TOPIC}")
    try:
        for record in consumer:
            class SensorMessage:
                def __init__(self, payload):
                    self.payload = payload
            on_message(client, None, SensorMessage(record.value))
    finally:
        consumer.close()


def start_control_logic():
    """Start Kafka control; MQTT sensor input can be enabled explicitly."""
    client = None
    mqtt_started = False
    try:
        # Avoid processing both MQTT and Kafka copies of the same reading.
        if os.getenv("USE_MQTT_SENSOR_INPUT", "false").lower() == "true":
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            client.on_connect = on_connect
            client.on_message = on_message
            client.connect(MQTT_BROKER, MQTT_PORT, 60)
            client.loop_start()
            mqtt_started = True
            print("Starting IoT control logic with MQTT sensor input...")
            import time
            while True:
                time.sleep(1)
        else:
            print("Starting IoT control logic with Kafka sensor input...")
            if os.getenv("PROCESS_HISTORICAL_TELEMETRY", "false").lower() == "true":
                process_database_data(client)
            start_kafka_consumer(client)
    except KeyboardInterrupt:
        print("Stopping IoT control logic...")
    finally:
        if mqtt_started:
            client.loop_stop()
            client.disconnect()
        if _command_producer is not None:
            _command_producer.flush()
            _command_producer.close()
        pool.close()


if __name__ == "__main__":
    start_control_logic()
