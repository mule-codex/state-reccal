# State-Reccal

A filesystem and MariaDB snapshot utility for creating portable JSON representations of a project’s source tree and database state.

`state-reccal` recursively scans a directory, captures metadata and readable file contents, optionally exports an entire MariaDB database, and produces a timestamped JSON snapshot for archival, AI ingestion, auditing, debugging, or environment reconstruction.

---

## Features

* Recursive filesystem scanning
* SHA256 hashing for file integrity verification
* Readable text file content extraction
* Automatic exclusion of:

  * binaries
  * media files
  * lockfiles
  * build artifacts
  * secrets
  * generated snapshots
* MariaDB full database export
* Timestamped snapshot generation
* JSON output suitable for:

  * AI context ingestion
  * backups
  * state reconstruction
  * repository analysis
  * compliance auditing

---

## What Gets Captured

### Filesystem Metadata

For each file:

* filename
* relative path
* extension
* size
* last modified timestamp
* SHA256 hash
* readability status

### File Contents

Readable text-based files are embedded directly into the snapshot.

Supported readable types include:

* Python
* JavaScript / TypeScript
* JSON
* Markdown
* YAML
* HTML/CSS
* Shell scripts
* XML
* plain text

### MariaDB Export

If database credentials are provided:

* all tables are discovered
* all rows are exported
* column definitions are captured
* datetimes are normalized
* binary data is safely converted

---

# Installation

## 1. Clone Repository

```bash
git clone https://github.com/mule-codex/state-reccal.git

cd state-reccal
```

## 2. Install Dependencies

```bash
pip install mariadb
```

---

# Usage

Run the script:

```bash
python snapshot.py
```

The script will prompt for MariaDB credentials:

```text
MariaDB Configuration
---------------------
DB Host [localhost]:
DB Port [3306]:
DB User [root]:
DB Password:
Database Name:
```

If no database name is provided, database export is skipped.

---

# Output

Snapshots are written into:

```text
state-reccal/
```

Example output:

```text
state-reccal/snapshot_20260523_145901.json
```

---

# Example Snapshot Structure

```json
{
  "scan_timestamp_utc": "2026-05-23T14:59:01Z",
  "root_directory": "/project",
  "files": [
    {
      "name": "app.py",
      "relative_path": "src/app.py",
      "extension": ".py",
      "size_bytes": 9321,
      "modified_utc": "2026-05-22T10:11:12Z",
      "sha256": "abc123...",
      "readable": true,
      "content": "print('hello world')"
    }
  ],
  "database": {
    "database": "production_db",
    "tables": {
      "users": {
        "row_count": 120,
        "columns": ["id", "email"],
        "rows": []
      }
    }
  },
  "summary": {
    "total_files": 84,
    "readable_files": 51,
    "unreadable_files": 33,
    "total_size_bytes": 1039203
  }
}
```

---

# Default Exclusions

## Directories

```text
node_modules
.git
dist
build
.next
coverage
__pycache__
android
ios
```

## File Types

```text
png
jpg
mp4
zip
exe
pdf
woff
apk
```

## Secret Files

```text
.env
.pem
.key
```

---

# Security Notes

This tool intentionally skips:

* environment secrets
* PEM/private key files
* binary assets
* generated snapshots
* hidden files (unless explicitly allowed)

However:

* database exports may contain sensitive production data
* readable source files may include secrets hardcoded into codebases
* snapshots should be stored securely

Do not commit generated snapshots into public repositories.

---

# Use Cases

## AI Codebase Ingestion

Generate portable project snapshots for LLM context loading and agent memory systems.

## Environment Auditing

Capture complete application state before deployments or migrations.

## Backup & Recovery

Preserve filesystem + database state in a single structured artifact.

## Forensics & Diffing

Compare snapshots across deployments or incidents.

## Documentation Generation

Feed structured project state into automated documentation pipelines.

---

# Configuration

Main configuration variables:

```python
TARGET_DIRECTORY = "./"
OUTPUT_FOLDER = "state-reccal"

MAX_FILE_SIZE = 2 * 1024 * 1024
```

---

# Requirements

* Python 3.10+
* MariaDB Python connector

Install:

```bash
pip install mariadb
```

---

# Recommended Improvements

Potential future upgrades:

* incremental snapshot diffs
* compression support
* PostgreSQL support
* SQLite support
* parallel scanning
* encryption at rest
* snapshot signing
* cloud export
* ignore file support (`.snapshotignore`)
* chunked export for massive datasets

---

# License

MIT License

---

# Disclaimer

This utility can export entire databases and source trees. Use responsibly and ensure compliance with your organization's security and privacy requirements.
