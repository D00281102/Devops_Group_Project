import os
from pathlib import Path

from psycopg.conninfo import make_conninfo
from dotenv import load_dotenv

#Loading the .env file that will live one folder up from this file
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

REQUIRED_DATABASE_SETTINGS = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
)

missing_settings = [
    setting for setting in REQUIRED_DATABASE_SETTINGS
    if not os.getenv(setting)
]

if missing_settings:
    raise RuntimeError(
        "Missing required database configuration: "
        + ", ".join(missing_settings)
        + ". Set these as environment variables or in Prototype/.env."
    )

DB_HOST = os.environ["DB_HOST"]
try:
    DB_PORT = int(os.environ["DB_PORT"])
except ValueError as exc:
    raise RuntimeError("DB_PORT must be an integer.") from exc
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]

<<<<<<< HEAD
# Connection string that safely handles reserved characters in credentials.
DATABASE_URL = make_conninfo(
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD,
)
=======
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
>>>>>>> c87348d31fe21f580ffeab3f8440725126810b62
