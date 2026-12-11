import logging
import random
import string
import tempfile
import unittest
from pathlib import Path

import recovery.compactor as compactor_mod
import recovery.recovery as recovery_mod
from storage.store import KVStore


class TestKVStore(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "store.log"
        self.tmp_log_file = Path(self.tmp_dir.name) / "store.log.tmp"

        # Redirect recovery & compactor paths to temp dir so logs/store.log is untouched
        self._orig_rec_file = recovery_mod.LOGGING_FILE
        self._orig_cmp_file = compactor_mod.LOGGING_FILE
        self._orig_cmp_tmp = compactor_mod.TMP_FILE
        recovery_mod.LOGGING_FILE = self.log_file
        compactor_mod.LOGGING_FILE = self.log_file
        compactor_mod.TMP_FILE = self.tmp_log_file

        # Point root logger's FileHandler at the temp log file
        root_logger = logging.getLogger()
        self._orig_handlers = list(root_logger.handlers)
        for h in self._orig_handlers:
            root_logger.removeHandler(h)

        self._test_handler = logging.FileHandler(self.log_file, mode="w")
        self._test_handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        root_logger.addHandler(self._test_handler)

        self.store = KVStore()

    def tearDown(self):
        root_logger = logging.getLogger()
        root_logger.removeHandler(self._test_handler)
        self._test_handler.close()
        for h in self._orig_handlers:
            root_logger.addHandler(h)

        recovery_mod.LOGGING_FILE = self._orig_rec_file
        compactor_mod.LOGGING_FILE = self._orig_cmp_file
        compactor_mod.TMP_FILE = self._orig_cmp_tmp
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


if __name__ == "__main__":
    unittest.main()
