import logging
from pathlib import Path
import sys
from config.config import project_path

log_path = project_path("outputs/logs")
log_path.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_path / "app.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)


def get_logger(name):
    return logging.getLogger(name)
