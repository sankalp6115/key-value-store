import os
import shlex
import threading
from pathlib import Path
from dotenv import load_dotenv
import time
from logger.logger import logger

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_FILE = LOGGING_DIR / "store.log"


class KVStore:
    def __init__(self, max_log_bytes: int = 1024 * 1024):
        self.store = {}
        self._lock = threading.Lock()
        self.max_log_bytes = max_log_bytes
        self.last_compacted_size = 0
        self.log_size_check_counter = 0
        self.log_size_check_threshold = 2000
        self.time_to_cycle_log = False

    def put(self, key, val):
        key = key.strip()
        val = val.strip()
        with self._lock:
            if key in self.store:
                logger.info(f"REPLACE {shlex.quote(key)} {shlex.quote(val)}")
            else:
                logger.info(f"PUT {shlex.quote(key)} {shlex.quote(val)}")
            self.store[key] = val
        return "OK"

    def get(self, key):
        key = key.strip()
        with self._lock:
            if key in self.store:
                logger.info(f"GET {shlex.quote(key)}")
                return self.store.get(key)
            else:
                logger.error(f"GET_NF {shlex.quote(key)}")
                return "NF"

    def delete(self, key):
        key = key.strip()
        with self._lock:
            if key in self.store:
                logger.info(f"DELETE {shlex.quote(key)}")
                return self.store.pop(key)
            else:
                logger.error(f"DELETE_NF {shlex.quote(key)}")
                return "NF"

    def get_log_size(self) -> int:
        if not LOGGING_FILE.exists():
            return 0
        return LOGGING_FILE.stat().st_size

    # will check size of doc only after 2000 entries
    def compact_log(self) -> bool:
        if self.log_size_check_counter > self.log_size_check_threshold:
            self.log_size_check_counter = 0
            print("Running compaction")
            with self._lock:
                before_size = self.get_log_size()
                from recovery import compactor

                compactor.compact()
                self.last_compacted_size = self.get_log_size()
                if self.last_compacted_size > self.max_log_bytes:
                    self.time_to_cycle_log = True
                return True

        else:
            self.log_size_check_counter+=1

        if self.time_to_cycle_log:
            with self._lock:
                if self.time_to_cycle_log:
                    archive_file = LOGGING_DIR / f"store.{int(time.time())}.log"
                    if LOGGING_FILE.exists():
                        os.replace(LOGGING_FILE, archive_file)
                    LOGGING_FILE.touch()
                    self.time_to_cycle_log = False