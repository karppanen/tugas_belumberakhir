import pyautogui
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ApplicationController:
    KEYS = {
        "play_pause": "playpause", "stop": "stop", "volume_up": "volumeup",
        "volume_down": "volumedown", "next": "nexttrack", "previous": "prevtrack",
    }

    def __init__(self):
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1

    def execute(self, command):
        key = self.KEYS.get(command)
        if key is None:
            return False
        try:
            pyautogui.press(key)
            logger.info("Command executed: %s", command)
            return True
        except Exception:
            logger.exception("Gagal menjalankan command %s", command)
            return False
