# key-val-museum

A lightweight, append-only-log key-value store in Python with crash recovery, atomic log compaction, a CLI, and an interactive REPL.

## Features

- **In-memory key-value store** (`KVStore` in `storage/store.py`) supporting `put`, `get`, and `delete`.
- **Append-only operation log** (`logger/logger.py`) using `shlex.quote` to safely persist keys and values with spaces or quotes.
- **Crash recovery** (`recovery/recovery.py`) that replays `PUT`, `REPLACE`, and `DELETE` records on startup while skipping read-only ops and reporting malformed lines.
- **Atomic log compaction** (`recovery/compactor.py`) that collapses history into `PUT` entries for live keys only, writes to a temporary file, `fsync`s, and swaps via `os.replace`.
- **CLI & Interactive REPL** (`cli.py`, `main.py`).

## Project Structure

```text
key_val_museum/
├── cli.py                  # Subcommand CLI entry point
├── main.py                 # Interactive REPL
├── storage/store.py        # KVStore implementation
├── logger/logger.py        # Append-only logger configuration
├── recovery/
│   ├── recovery.py         # Log replay & corruption reporting
│   └── compactor.py        # Atomic log compaction
├── test/test.py            # Unit tests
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

```bash
uv run python3 -m unittest discover -s test -p "test*.py" -v
```
