from pathlib import Path

from app.database import get_connection, DATABASE_PATH


PROJECT_ROOT = Path(__file__).resolve().parent


def initialise_database():
    connection = get_connection()
    try:
        schema_path = PROJECT_ROOT / "database" / "schema.sql"
        sample_path = PROJECT_ROOT / "database" / "sample_data.sql"

        connection.executescript(schema_path.read_text(encoding="utf-8"))
        connection.executescript(sample_path.read_text(encoding="utf-8"))
        connection.commit()

        print(f"Database ready: {DATABASE_PATH}")
        for table in ("customers", "recipients", "transfers"):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table.title()}: {count}")
    finally:
        connection.close()


if __name__ == "__main__":
    initialise_database()
