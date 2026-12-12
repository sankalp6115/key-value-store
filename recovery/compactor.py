import logging
import os
from pathlib import Path
import shlex
import sys
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
sys.path.append(str(ROOT_DIR))

from recovery.recovery import MUTATION_OPS, READ_OPS

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_FILE = LOGGING_DIR / "store.log"
TMP_FILE = LOGGING_DIR / "store.log.tmp"


def compact() -> None:
    if not LOGGING_FILE.exists():
        return

    # key -> (val, original_timestamp)
    live_entries: dict[str, tuple[str, str]] = {}

    with open(LOGGING_FILE, "r") as file:
        for log_line in file:
            log_line = log_line.strip()
            if not log_line or "key_val_museum: " not in log_line:
                continue

            prefix, msg_part = log_line.split("key_val_museum: ", 1)
            timestamp = prefix.split(" [", 1)[0].strip()

            try:
                tokens = shlex.split(msg_part.strip())
            except ValueError:
                continue

            if not tokens or tokens[0] in READ_OPS or tokens[0] not in MUTATION_OPS:
                continue

            op = tokens[0]
            if op in ("PUT", "REPLACE") and len(tokens) >= 3:
                key = tokens[1].strip()
                val = tokens[2].strip()
                live_entries[key] = (val, timestamp)
            elif op == "DELETE" and len(tokens) >= 2:
                live_entries.pop(tokens[1].strip(), None)

    with open(TMP_FILE, "w") as out:
        for key, (val, timestamp) in live_entries.items():
            out.write(
                f"{timestamp} [INFO] key_val_museum: PUT {shlex.quote(key)} {shlex.quote(val)}\n"
            )
        out.flush()
        os.fsync(out.fileno())

    os.replace(TMP_FILE, LOGGING_FILE)

    for h in logging.getLogger("key_val_museum").handlers:
        if isinstance(h, logging.FileHandler) and Path(h.baseFilename).resolve() == LOGGING_FILE.resolve():
            h.close()
            h.mode = "a"
            h.stream = h._open()


if __name__ == "__main__":
    compact()
