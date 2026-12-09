"""Create and seed the MySQL database from the same scripts used in Workbench."""
import argparse
from pathlib import Path

from mysql.connector import Error

from db import connect, database_name

ROUTINES = "03_routines.sql"
SCRIPTS = ("01_schema.sql", "02_sample_data.sql", ROUTINES)
UPGRADE = ("06_upgrade_abl2.sql", ROUTINES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reset", metavar="DATABASE", help="Drop and recreate DB_NAME. Supply its exact name.")
    mode.add_argument("--upgrade", action="store_true", help="Extend an existing CourseLedger DB_NAME and preserve its data.")
    args = parser.parse_args()
    try:
        name = database_name()
        if args.reset is not None and args.reset != name:
            parser.error("--reset must match DB_NAME exactly.")
        with connect(select_database=False) as conn, conn.cursor(buffered=True) as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            major, minor, patch = (int(part) for part in version.split("-")[0].split(".")[:3])
            if major != 8 or (major, minor, patch) < (8, 0, 16):
                parser.exit(1, f"MySQL 8.0.16 or newer MySQL 8.x is required. Connected to {version}.\n")

            if not args.upgrade:
                if args.reset is not None:
                    cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")
                cursor.execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
            conn.database = name
            if args.upgrade:
                for table in ("Student", "Course", "Enrollment", "ExamResult"):
                    cursor.execute(f"SELECT 1 FROM {table} LIMIT 0")
                    cursor.fetchall()

            for filename in UPGRADE if args.upgrade else SCRIPTS:
                path = Path(__file__).with_name("sql") / filename
                cursor.execute(path.read_text(encoding="utf-8"))
                while True:
                    if cursor.with_rows:
                        cursor.fetchall()
                    if not cursor.nextset():
                        break
                print(f"Applied {filename}")
            print(f"Ready: {name} on MySQL {version}")
    except (Error, KeyError, ValueError) as error:
        if isinstance(error, Error) and error.errno == 1007:
            parser.exit(1, f"{name} already exists. Use --upgrade to install the DBMS objects without replacing records.\n")
        parser.exit(1, f"Database setup failed: {error}\n")


if __name__ == "__main__":
    main()
