from fastapi import FastAPI
import os
from pathlib import Path
import shlex
import sys
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")
sys.path.append(str(ROOT_DIR))

from recovery import recovery, compactor
from storage.store import KVStore

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_FILE = LOGGING_DIR / "store.log"

app = FastAPI()
store = KVStore()
recovery.recovery(store)

@app.get("/")
def root():
    return {
        "status": "Server is running"
    }

@app.post("/api")
def put(key,val):
    store.put(key,val)

    store.compact_log()

    return {
        "status": "put success",
        "key": key,
        "value": val
    }

@app.get("/api")
def get(key):
    val = store.get(key)

    store.compact_log()

    return {
        "status": "get success",
        "key": key,
        "value": val
    }

@app.delete("/api")
def delete(key):
    store.delete(key)

    store.compact_log()

    return {
        "status": "delete success",
        "key": key
    }

@app.get("/api/store/")
def storePrint():
    
    size = store.get_log_size()
    print(size)

    return store.store

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app",port=8000,host="0.0.0.0",reload=True)