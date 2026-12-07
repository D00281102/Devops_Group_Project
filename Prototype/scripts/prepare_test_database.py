import os

import psycopg


EXPECTED_DATABASE = "controldb_combined_test"


def main():
    database = os.getenv("TEST_DB_NAME", EXPECTED_DATABASE)
    if database != EXPECTED_DATABASE:
        raise RuntimeError(
            f"Refusing to prepare database {database!r}; "
            f"TEST_DB_NAME must be {EXPECTED_DATABASE!r}."
        )

    host = os.getenv("TEST_DB_HOST", "")
    if host not in ("127.0.0.1", "localhost"):
        raise RuntimeError(
            "Refusing to prepare a remote database; TEST_DB_HOST must be "
            "'127.0.0.1' or 'localhost'."
        )

    required_settings = (
        "TEST_DB_HOST",
        "TEST_DB_PORT",
        "TEST_DB_USER",
        "TEST_DB_PASSWORD",
    )
    missing_settings = [
        setting for setting in required_settings
        if not os.getenv(setting)
    ]
    if missing_settings:
        raise RuntimeError(
            "Missing test database configuration: "
            + ", ".join(missing_settings)
        )

    connection_settings = {
        "host": host,
        "port": int(os.environ["TEST_DB_PORT"]),
        "dbname": database,
        "user": os.environ["TEST_DB_USER"],
        "password": os.environ["TEST_DB_PASSWORD"],
    }

    migrations_directory = os.path.join(
        os.path.dirname(__file__), "..", "migrations"
    )

    with psycopg.connect(**connection_settings) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS control_settings (
                    id SERIAL PRIMARY KEY,
                    temperature_threshold DOUBLE PRECISION NOT NULL,
                    humidity_threshold DOUBLE PRECISION NOT NULL,
                    light_enabled BOOLEAN NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            for migration_name in (
                "002_combined_control_db_schema.sql",
                "003_iot_telemetry_data.sql",
            ):
                migration_path = os.path.join(
                    migrations_directory, migration_name
                )
                with open(migration_path, encoding="utf-8") as migration:
                    cursor.execute(migration.read())

            cursor.execute(
                """
                INSERT INTO users (user_id, full_name, email, password_hash)
                VALUES
                    (1, 'Acceptance Admin', 'acceptance-admin@example.test',
                     'not-a-real-password-hash'),
                    (2, 'Acceptance Member', 'acceptance-member@example.test',
                     'not-a-real-password-hash')
                ON CONFLICT (user_id) DO UPDATE SET
                    full_name = EXCLUDED.full_name,
                    email = EXCLUDED.email,
                    password_hash = EXCLUDED.password_hash
                """
            )
            cursor.execute(
                """
                SELECT setval(
                    pg_get_serial_sequence('users', 'user_id'),
                    GREATEST((SELECT MAX(user_id) FROM users), 1)
                )
                """
            )

    print(
        "Prepared isolated acceptance database and seeded test users."
    )


if __name__ == "__main__":
    main()
