import os

# Defaults to a local SQLite file so the API runs (and tests pass) without Postgres.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
