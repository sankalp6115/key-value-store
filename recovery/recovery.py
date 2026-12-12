import os
from pathlib import Path
import shlex
import sys
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from storage.store import KVStore
from logger.logger import logger

load_dotenv(ROOT_DIR / ".env")

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_FILE = LOGGING_DIR / "store.log"

MUTATION_OPS = {"PUT", "REPLACE", "DELETE"}
READ_OPS = {"GET", "GET_NF", "DELETE_NF"}


def _replay_file(store: KVStore, log_file: Path) -> list[str]:
    corrupted_records = []

    with open(log_file, "r") as file:
        for line_num, log_line in enumerate(file, start=1):
            log_line = log_line.strip()
            if not log_line:
                continue

            if "key_val_museum: " not in log_line:
                msg = f"{log_file.name} Line {line_num}: Malformed record (missing logger prefix) -> '{log_line}'"
                print(f"[RECOVERY WARNING] {msg}")
                corrupted_records.append(msg)
                continue

            msg_part = log_line.split("key_val_museum: ", 1)[1].strip()

            try:
                tokens = shlex.split(msg_part)
            except ValueError as err:
                msg = f"{log_file.name} Line {line_num}: Syntax error in record ({err}) -> '{msg_part}'"
                print(f"[RECOVERY WARNING] {msg}")
                corrupted_records.append(msg)
                continue

            if not tokens:
                continue

            operation = tokens[0]

            # Skip read-only ops (GET, GET_NF, DELETE_NF)
            if operation in READ_OPS:
                continue

            # Flag unknown operations
            if operation not in MUTATION_OPS:
                msg = f"{log_file.name} Line {line_num}: Unknown operation type '{operation}' -> '{msg_part}'"
                print(f"[RECOVERY WARNING] {msg}")
                corrupted_records.append(msg)
                continue

            # Handle PUT and REPLACE (needs key and value)
            if operation in ("PUT", "REPLACE"):
                if len(tokens) < 3:
                    msg = f"{log_file.name} Line {line_num}: Missing key or value for {operation} (expected 2 args, got {len(tokens) - 1}) -> '{msg_part}'"
                    print(f"[RECOVERY WARNING] {msg}")
                    corrupted_records.append(msg)
                    continue
                store.put(tokens[1], tokens[2])

            # Handle DELETE (needs key)
            elif operation == "DELETE":
                if len(tokens) < 2:
                    msg = f"{log_file.name} Line {line_num}: Missing key for DELETE (expected 1 arg, got 0) -> '{msg_part}'"
                    print(f"[RECOVERY WARNING] {msg}")
                    corrupted_records.append(msg)
                    continue
                store.delete(tokens[1])

    return corrupted_records


def recovery(store: KVStore) -> list[str]:
    log_dir = LOGGING_FILE.parent
    archives = sorted(
        (p for p in log_dir.glob("store.*.log") if len(p.stem.split(".")) == 2 and p.stem.split(".")[1].isdigit()),
        key=lambda p: int(p.stem.split(".")[1]),
    )
    files_to_replay = [*archives, LOGGING_FILE]

    store.store.clear()
    logger.disabled = True
    corrupted_records = []

    try:
        for log_file in files_to_replay:
            if log_file.exists():
                corrupted_records.extend(_replay_file(store, log_file))
    finally:
        logger.disabled = False

    return corrupted_records