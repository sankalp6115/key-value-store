import logging
import random
import string
import tempfile
import unittest
from pathlib import Path

import recovery.compactor as compactor_mod
import recovery.recovery as recovery_mod
import storage.store as store_mod
from storage.store import KVStore


class TestKVStore(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "store.log"
        self.tmp_log_file = Path(self.tmp_dir.name) / "store.log.tmp"

        # Redirect recovery, compactor, & store paths to temp dir so logs/store.log is untouched
        self._orig_rec_file = recovery_mod.LOGGING_FILE
        self._orig_cmp_file = compactor_mod.LOGGING_FILE
        self._orig_cmp_tmp = compactor_mod.TMP_FILE
        self._orig_store_file = store_mod.LOGGING_FILE
        recovery_mod.LOGGING_FILE = self.log_file
        compactor_mod.LOGGING_FILE = self.log_file
        compactor_mod.TMP_FILE = self.tmp_log_file
        store_mod.LOGGING_FILE = self.log_file

        # Point key_val_museum logger's FileHandler at the temp log file
        kv_logger = logging.getLogger("key_val_museum")
        self._orig_handlers = list(kv_logger.handlers)
        for h in self._orig_handlers:
            kv_logger.removeHandler(h)

        self._test_handler = logging.FileHandler(self.log_file, mode="w")
        self._test_handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        kv_logger.addHandler(self._test_handler)

        self.store = KVStore()

    def tearDown(self):
        kv_logger = logging.getLogger("key_val_museum")
        kv_logger.removeHandler(self._test_handler)
        self._test_handler.close()
        for h in self._orig_handlers:
            kv_logger.addHandler(h)

        recovery_mod.LOGGING_FILE = self._orig_rec_file
        compactor_mod.LOGGING_FILE = self._orig_cmp_file
        compactor_mod.TMP_FILE = self._orig_cmp_tmp
        store_mod.LOGGING_FILE = self._orig_store_file
        self.tmp_dir.cleanup()

    def test_bulk_put_and_get(self):
        pairs = {f"key_{i}": f"val_{i}" for i in range(100)}

        for k, v in pairs.items():
            self.assertEqual(self.store.put(k, v), "OK")

        for k, v in pairs.items():
            self.assertEqual(self.store.get(k), v)

    def test_random_values(self):
        for _ in range(20):
            k = "".join(random.choices(string.ascii_lowercase, k=6))
            v = "".join(random.choices(string.ascii_lowercase, k=10))
            self.store.put(k, v)
            self.assertEqual(self.store.get(k), v)

    def test_delete_and_missing(self):
        self.store.put("a", "1")
        self.assertEqual(self.store.delete("a"), "1")
        self.assertEqual(self.store.get("a"), "NF")
        self.assertEqual(self.store.delete("a"), "NF")

    def test_recovery_with_quotes_and_spaces(self):
        self.store.put("user name", "it's a \"test\"")
        self.store.put("temp", "gone")
        self.store.delete("temp")
        self._test_handler.flush()

        recovered = KVStore()
        corrupted = recovery_mod.recovery(recovered)
        self.assertEqual(corrupted, [])
        self.assertEqual(recovered.store, {"user name": "it's a \"test\""})

    def test_compaction_removes_obsolete_entries(self):
        self.store.put("a", "1")
        self.store.put("a", "2")
        self.store.get("a")
        self.store.get("missing")
        self.store.put("b", "temp")
        self.store.delete("b")
        self.store.put("c", "it's ok")
        self._test_handler.flush()

        compactor_mod.compact()

        lines = self.log_file.read_text().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(all("PUT " in line for line in lines))

        recovered = KVStore()
        corrupted = recovery_mod.recovery(recovered)
        self.assertEqual(corrupted, [])
        self.assertEqual(recovered.store, {"a": "2", "c": "it's ok"})

    def test_auto_compact_threshold_and_backoff(self):
        small_store = KVStore(max_log_bytes=100)
        small_store.log_size_check_threshold = 0
        for i in range(10):
            small_store.put(f"k{i}", f"value_{i}")
        self._test_handler.flush()

        # First call increments counter (0 -> 1), second triggers compaction (1 > 0)
        self.assertFalse(bool(small_store.compact_log()))
        self.assertTrue(small_store.compact_log())
        # Counter reset to 0, so immediate next call is throttled
        self.assertFalse(bool(small_store.compact_log()))

    def test_compaction_preserves_original_timestamps(self):
        self.log_file.write_text(
            "2026-01-01 10:00:00,000 [INFO] key_val_museum: PUT a 1\n"
            "2026-01-02 11:00:00,000 [INFO] key_val_museum: REPLACE a 2\n"
            "2026-01-03 12:00:00,000 [INFO] key_val_museum: PUT b 3\n"
        )

        compactor_mod.compact()

        lines = self.log_file.read_text().strip().splitlines()
        self.assertEqual(
            lines,
            [
                "2026-01-02 11:00:00,000 [INFO] key_val_museum: PUT a 2",
                "2026-01-03 12:00:00,000 [INFO] key_val_museum: PUT b 3",
            ],
        )

    def test_recovery_replays_rotated_archives_in_order(self):
        archive_1 = Path(self.tmp_dir.name) / "store.100.log"
        archive_2 = Path(self.tmp_dir.name) / "store.200.log"
        archive_1.write_text(
            "2026-01-01 10:00:00,000 [INFO] key_val_museum: PUT a 1\n"
            "2026-01-01 10:01:00,000 [INFO] key_val_museum: PUT b 1\n"
        )
        archive_2.write_text(
            "2026-01-02 10:00:00,000 [INFO] key_val_museum: REPLACE a 2\n"
            "2026-01-02 10:01:00,000 [INFO] key_val_museum: DELETE b\n"
        )
        self.log_file.write_text(
            "2026-01-03 10:00:00,000 [INFO] key_val_museum: PUT c 3\n"
        )

        recovered = KVStore()
        corrupted = recovery_mod.recovery(recovered)
        self.assertEqual(corrupted, [])
        self.assertEqual(recovered.store, {"a": "2", "c": "3"})


if __name__ == "__main__":
    unittest.main()
