import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Load the environment variables from Prototype/.env
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

REQUIRED_CONTROL_DB_SETTINGS = (
    "CONTROL_DB_HOST",
    "CONTROL_DB_PORT",
    "CONTROL_DB_NAME",
    "CONTROL_DB_USER",
    "CONTROL_DB_PASSWORD",
)
missing_settings = [
    setting for setting in REQUIRED_CONTROL_DB_SETTINGS
    if not os.getenv(setting)
]

if missing_settings:
    raise RuntimeError(
        "Missing required control database configuration: "
        + ", ".join(missing_settings)
        + ". Set these as environment variables or in Prototype/.env."
    )

CONTROL_DB_HOST = os.environ["CONTROL_DB_HOST"]
try:
    CONTROL_DB_PORT = int(os.environ["CONTROL_DB_PORT"])
except ValueError as exc:
    raise RuntimeError("CONTROL_DB_PORT must be an integer.") from exc
CONTROL_DB_NAME = os.environ["CONTROL_DB_NAME"]
CONTROL_DB_USER = os.environ["CONTROL_DB_USER"]
CONTROL_DB_PASSWORD = os.environ["CONTROL_DB_PASSWORD"]


def get_control_connection():
    return psycopg.connect(
        host=CONTROL_DB_HOST,
        port=CONTROL_DB_PORT,
        dbname=CONTROL_DB_NAME,
        user=CONTROL_DB_USER,
        password=CONTROL_DB_PASSWORD,
    )
