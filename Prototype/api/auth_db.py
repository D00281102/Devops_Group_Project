
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Load environment variables from Prototype/.env
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

REQUIRED_AUTH_DB_SETTINGS = (
    "AUTH_DB_HOST",
    "AUTH_DB_PORT",
    "AUTH_DB_NAME",
    "AUTH_DB_USER",
    "AUTH_DB_PASSWORD",
)
missing_settings = [
    setting for setting in REQUIRED_AUTH_DB_SETTINGS
    if not os.getenv(setting)
]

if missing_settings:
    raise RuntimeError(
        "Missing required authentication database configuration: "
        + ", ".join(missing_settings)
        + ". Set these as environment variables or in Prototype/.env."
    )


def get_auth_connection():
    """Connect to the authentication database."""

    return psycopg.connect(
        host=os.getenv("AUTH_DB_HOST"),
        port=int(os.getenv("AUTH_DB_PORT")),
        dbname=os.getenv("AUTH_DB_NAME"),
        user=os.getenv("AUTH_DB_USER"),
        password=os.getenv("AUTH_DB_PASSWORD"),
	connect_timeout=5,
    )
