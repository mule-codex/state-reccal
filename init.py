import os
import json
import hashlib
import mimetypes
import mariadb
import getpass

from pathlib import Path
from datetime import datetime

# ---------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------

TARGET_DIRECTORY = "./"
OUTPUT_FOLDER = "state-reccal"

TIMESTAMP = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
OUTPUT_JSON = f"snapshot_{TIMESTAMP}.json"

MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB max

SNAPSHOT_PREFIX = "snapshot_"

# ---------------------------------------------------
# DATABASE CONFIG PROMPT
# ---------------------------------------------------

def prompt_database_config():

    print("\nMariaDB Configuration")
    print("---------------------")

    host = input("DB Host [localhost]: ").strip() or "localhost"

    port_input = input("DB Port [3306]: ").strip()

    try:
        port = int(port_input) if port_input else 3306
    except ValueError:
        print("Invalid port. Using default 3306.")
        port = 3306

    user = input("DB User [root]: ").strip() or "root"

    password = getpass.getpass("DB Password: ")

    database = input("Database Name: ").strip()

    if not database:
        print("No database provided. Database export will be skipped.")
        return None

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database
    }

# ---------------------------------------------------
# CURRENT SCRIPT (self-exclusion safety)
# ---------------------------------------------------

CURRENT_SCRIPT = Path(__file__).resolve()

# ---------------------------------------------------
# EXCLUSIONS
# ---------------------------------------------------

EXCLUDED_DIRS = {
    "node_modules",
    ".git",
    ".expo",
    ".expo-shared",
    "android",
    "ios",
    "dist",
    "build",
    ".next",
    ".turbo",
    ".cache",
    ".vscode",
    "__pycache__",
    "coverage",
    "tmp",
    "temp",
    OUTPUT_FOLDER
}

EXCLUDED_FILES = {
    ".DS_Store",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml"
}

EXCLUDED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
    ".mp4", ".mov", ".avi", ".mp3", ".wav",
    ".zip", ".tar", ".gz",
    ".apk", ".aab", ".exe", ".dll", ".so", ".bin",
    ".ttf", ".otf", ".woff", ".woff2",
    ".pdf"
}

SECRET_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".pem",
    ".key"
}

READABLE_EXTENSIONS = {
    ".txt", ".md", ".json",
    ".js", ".jsx", ".ts", ".tsx",
    ".py",
    ".html", ".css", ".scss",
    ".yaml", ".yml", ".xml",
    ".sh"
}

# ---------------------------------------------------
# HELPERS
# ---------------------------------------------------

def calculate_hash(filepath):

    sha256 = hashlib.sha256()

    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(8192):
                sha256.update(chunk)

        return sha256.hexdigest()

    except Exception as e:
        return f"HASH_ERROR: {str(e)}"


def is_readable_text(filepath):

    ext = Path(filepath).suffix.lower()

    if ext in EXCLUDED_EXTENSIONS:
        return False

    if ext in READABLE_EXTENSIONS:
        return True

    mime_type, _ = mimetypes.guess_type(filepath)

    return bool(mime_type and mime_type.startswith("text"))


def read_file_content(filepath):

    try:
        size = os.path.getsize(filepath)

        if size > MAX_FILE_SIZE:
            return f"[FILE TOO LARGE: {size} bytes]"

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    except Exception as e:
        return f"[READ ERROR: {str(e)}]"


def should_skip_file(path):
    """Determine if file should be skipped."""

    path = Path(path).resolve()

    filename = path.name
    ext = path.suffix.lower()

    # Never ingest this script itself
    if path == CURRENT_SCRIPT:
        return True

    # Skip hidden files except explicitly handled secrets
    if filename.startswith(".") and filename not in SECRET_FILES:
        return True

    # Skip known excluded files
    if filename in EXCLUDED_FILES:
        return True

    # Skip secret files
    if filename in SECRET_FILES:
        return True

    # Skip excluded binary/media extensions
    if ext in EXCLUDED_EXTENSIONS:
        return True

    # Skip generated snapshot JSONs
    if ext == ".json" and filename.startswith(SNAPSHOT_PREFIX):
        return True

    return False


def get_file_info(filepath, base_directory):

    path = Path(filepath)

    try:

        if path.is_symlink():
            return None

        stat = path.stat()

        file_info = {
            "name": path.name,
            "relative_path": str(path.relative_to(base_directory)),
            "extension": path.suffix,
            "size_bytes": stat.st_size,
            "modified_utc": datetime.utcfromtimestamp(
                stat.st_mtime
            ).isoformat() + "Z",
            "sha256": calculate_hash(filepath),
            "readable": is_readable_text(filepath),
        }

        if file_info["readable"]:
            file_info["content"] = read_file_content(filepath)

        return file_info

    except Exception as e:
        return {
            "path": str(path),
            "error": str(e)
        }

# ---------------------------------------------------
# DATABASE INGEST
# ---------------------------------------------------

def get_database_connection(db_config):

    return mariadb.connect(**db_config)


def fetch_database_contents(db_config):
    """
    Dump entire MariaDB DB into JSON-compatible structure.
    """

    try:

        conn = get_database_connection(db_config)
        cursor = conn.cursor()

        database_dump = {
            "database": db_config["database"],
            "tables": {}
        }

        # Get all tables
        cursor.execute("SHOW TABLES")

        tables = [row[0] for row in cursor.fetchall()]

        for table_name in tables:

            print(f"Reading DB table: {table_name}")

            # Get column definitions
            cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")

            columns_info = cursor.fetchall()

            columns = [col[0] for col in columns_info]

            # Read table rows
            cursor.execute(f"SELECT * FROM `{table_name}`")

            rows = cursor.fetchall()

            formatted_rows = []

            for row in rows:

                row_data = {}

                for idx, value in enumerate(row):

                    column_name = columns[idx]

                    # Convert bytes
                    if isinstance(value, bytes):
                        try:
                            value = value.decode(
                                "utf-8",
                                errors="replace"
                            )
                        except Exception:
                            value = str(value)

                    # Convert datetime
                    if hasattr(value, "isoformat"):
                        value = value.isoformat()

                    row_data[column_name] = value

                formatted_rows.append(row_data)

            database_dump["tables"][table_name] = {
                "row_count": len(formatted_rows),
                "columns": columns,
                "rows": formatted_rows
            }

        cursor.close()
        conn.close()

        return database_dump

    except Exception as e:

        return {
            "database_error": str(e)
        }

# ---------------------------------------------------
# MAIN SCAN
# ---------------------------------------------------

def scan_directory(directory, db_config=None):

    snapshot = {
        "scan_timestamp_utc": datetime.utcnow().isoformat() + "Z",
        "root_directory": str(Path(directory).resolve()),
        "files": [],
        "database": {},
        "summary": {
            "total_files": 0,
            "readable_files": 0,
            "unreadable_files": 0,
            "total_size_bytes": 0
        }
    }

    # -----------------------------------------------
    # FILESYSTEM SCAN
    # -----------------------------------------------

    for root, dirs, files in os.walk(directory):

        dirs[:] = [
            d for d in dirs
            if d not in EXCLUDED_DIRS
            and not d.startswith(".")
        ]

        for filename in files:

            filepath = Path(root) / filename

            if should_skip_file(filepath):
                continue

            info = get_file_info(filepath, directory)

            if not info:
                continue

            snapshot["files"].append(info)

            snapshot["summary"]["total_files"] += 1

            if "size_bytes" in info:
                snapshot["summary"]["total_size_bytes"] += info["size_bytes"]

            if info.get("readable"):
                snapshot["summary"]["readable_files"] += 1
            else:
                snapshot["summary"]["unreadable_files"] += 1

    # -----------------------------------------------
    # DATABASE DUMP
    # -----------------------------------------------

    if db_config:

        print("\nDumping MariaDB database...\n")

        snapshot["database"] = fetch_database_contents(
            db_config
        )

    else:

        snapshot["database"] = {
            "skipped": "No database configuration provided."
        }

    return snapshot

# ---------------------------------------------------
# EXPORT
# ---------------------------------------------------

def save_snapshot(snapshot):

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    output_path = os.path.join(
        OUTPUT_FOLDER,
        OUTPUT_JSON
    )

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            snapshot,
            f,
            indent=2,
            ensure_ascii=False
        )

    return output_path

# ---------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------

if __name__ == "__main__":

    print(f"\nScanning: {TARGET_DIRECTORY}\n")

    db_config = prompt_database_config()

    snapshot = scan_directory(
        TARGET_DIRECTORY,
        db_config
    )

    output_path = save_snapshot(snapshot)

    print(f"\nSnapshot saved to:\n{output_path}\n")

    print("Summary:")
    print(json.dumps(snapshot["summary"], indent=2))

    if "database_error" in snapshot["database"]:

        print("\nDatabase Error:")
        print(snapshot["database"]["database_error"])

    elif "tables" in snapshot["database"]:

        print("\nDatabase tables captured:")

        print(
            json.dumps(
                list(snapshot["database"]["tables"].keys()),
                indent=2
            )
        )

    else:

        print("\nDatabase export skipped.")