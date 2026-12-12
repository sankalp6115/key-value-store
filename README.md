# key-val-museum

A lightweight, append-only-log key-value store in Python with crash recovery, timestamp-preserving atomic log compaction, log rotation, a FastAPI HTTP API, a CLI, and an interactive REPL.

## Features

- **In-memory key-value store** (`KVStore` in `storage/store.py`) supporting thread-safe `put`, `get`, and `delete`.
- **Append-only operation log** (`logger/logger.py`) using `WatchedFileHandler` and `shlex.quote` to safely persist keys and values with spaces or quotes across log rotations.
- **Timestamp-preserving atomic compaction** (`recovery/compactor.py`) that collapses history into `PUT` entries for live keys only, keeps each key's original `PUT`/`REPLACE` timestamp, writes to `store.log.tmp`, `fsync`s, and swaps via `os.replace`.
- **Automatic compaction & log rotation** (`KVStore.compact_log`) that periodically compacts the log and rotates oversized logs into `store.<timestamp>.log` archives.
- **Multi-file crash recovery** (`recovery/recovery.py`) that replays rotated `store.<timestamp>.log` archives in chronological order followed by `store.log`, skipping read-only ops and reporting malformed lines.
- **FastAPI Server, CLI & Interactive REPL** (`server.py`, `cli.py`, `main.py`).

## Project Structure

```text
key_val_museum/
├── server.py               # FastAPI HTTP server
├── cli.py                  # Subcommand CLI entry point
├── main.py                 # Interactive REPL
├── storage/store.py        # Thread-safe KVStore, auto-compaction & log rotation
├── logger/logger.py        # WatchedFileHandler append-only logger
├── recovery/
│   ├── recovery.py         # Multi-file log replay & corruption reporting
│   └── compactor.py        # Timestamp-preserving atomic log compaction
├── test/
│   ├── test.py             # Unit tests
│   └── manual_test.py      # HTTP load test script
└── pyproject.toml          # Project metadata & dependencies
```

## Setup

Requires Python `>=3.12`. Using `uv`:

```bash
uv sync
```

Optionally configure the log directory in `.env` (defaults to `logs`):

```env
LOGGING_DIR=logs
```

## Usage

### FastAPI Server (`server.py`)

```bash
uv run python3 server.py
```

Endpoints (default `http://localhost:8000`):
- `GET /` — health check
- `POST /api?key=...&val=...` — insert or update a key
- `GET /api?key=...` — retrieve a value (`"NF"` if not found)
- `DELETE /api?key=...` — delete a key
- `GET /api/store/` — return the full in-memory store

### CLI (`cli.py`)

```bash
# Insert or update a key
uv run python3 cli.py put mykey "my value"

# Retrieve a value (prints "NF" if not found)
uv run python3 cli.py get mykey

# Delete a key
uv run python3 cli.py delete mykey

# Print the entire store
uv run python3 cli.py print

# Compact the append-only log
uv run python3 cli.py compact

# Start the interactive REPL
uv run python3 cli.py interactive
```

### Interactive REPL (`main.py`)

```bash
uv run python3 main.py
```

Available REPL commands: `get`, `put`, `delete`, `print`, `recover`, `compact`, `exit`.

### Standalone Compaction

```bash
uv run python3 -m recovery.compactor
```

## Running Tests

### Unit Tests

```bash
uv run python3 -m unittest discover -s test -p "test*.py" -v
```

### HTTP Load Test (requires `server.py` running)

```bash
uv run python3 test/manual_test.py
```
