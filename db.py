"""Connection settings shared by Flask and the setup command."""
import os
import re

import mysql.connector


def database_name():
    name = os.environ.get("DB_NAME", "elearning_demo")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
        raise ValueError("DB_NAME must begin with a letter and contain only ASCII letters, digits, or underscores.")
    return name


def connect(*, select_database=True):
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ.get("DB_PASSWORD", ""),
        database=database_name() if select_database else None,
        autocommit=True,
        connection_timeout=5,
    )
