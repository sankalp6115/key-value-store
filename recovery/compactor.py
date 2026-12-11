import logging
import os
from pathlib import Path
import shlex
import sys
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
sys.path.append(str(ROOT_DIR))

from recovery.recovery import recovery
from storage.store import KVStore

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_FILE = LOGGING_DIR / "store.log"
TMP_FILE = LOGGING_DIR / "store.log.tmp"


def compact() -> None:
    tmp_store = KVStore()
    recovery(tmp_store)

    compactor_logger = logging.getLogger("key_val_museum_compaction")
    compactor_logger.setLevel(logging.INFO)
    compactor_logger.propagate = False

    handler = logging.FileHandler(TMP_FILE, mode="w")
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] key_val_museum: %(message)s")
    )
    compactor_logger.addHandler(handler)

    try:
        for key, val in tmp_store.store.items():
            compactor_logger.info(f"PUT {shlex.quote(key)} {shlex.quote(val)}")
        handler.flush()
        os.fsync(handler.stream.fileno())
    finally:
        compactor_logger.removeHandler(handler)
        handler.close()

    os.replace(TMP_FILE, LOGGING_FILE)

    for h in logging.getLogger().handlers:
        if isinstance(h, logging.FileHandler) and Path(h.baseFilename).resolve() == LOGGING_FILE.resolve():
            h.close()
            h.mode = "a"
            h.stream = h._open()


if __name__ == "__main__":
    compact()
