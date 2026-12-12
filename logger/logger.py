import logging
import logging.handlers
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

LOGGING_DIR = Path(os.getenv("LOGGING_DIR", "logs"))
LOGGING_DIR.mkdir(parents=True, exist_ok=True)
LOGGING_FILE = LOGGING_DIR / "store.log"
    
logger = logging.getLogger("key_val_museum")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = logging.handlers.WatchedFileHandler(LOGGING_FILE)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logger.addHandler(handler)
