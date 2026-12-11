import shlex
from logger.logger import logger


class KVStore:
    def __init__(self):
        self.store = {}

    def put(self, key, val):
        key = key.strip()
        val = val.strip()
        if key in self.store:
            logger.info(f"REPLACE {shlex.quote(key)} {shlex.quote(val)}")
        else:
            logger.info(f"PUT {shlex.quote(key)} {shlex.quote(val)}")
        self.store[key] = val
        return "OK"

    def get(self, key):
        key = key.strip()
        if key in self.store:
            logger.info(f"GET {shlex.quote(key)}")
            return self.store.get(key)
        else:
            logger.error(f"GET_NF {shlex.quote(key)}")
            return "NF"

    def delete(self, key):
        key = key.strip()
        if key in self.store:
            logger.info(f"DELETE {shlex.quote(key)}")
            return self.store.pop(key)
        else:
            logger.error(f"DELETE_NF {shlex.quote(key)}")
            return "NF"