import json
from pathlib import Path
from config.config import project_path

_default_map = {
    "open_palm": "play_pause",
    "fist": "stop",
    "thumb_up": "volume_up",
    "thumb_down": "volume_down",
    "two_fingers": "next",
    "one_finger": "previous",
}


def load_command_map():
    path = project_path("config/gesture_commands.json")
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return _default_map.copy()


def get_command_for_gesture(gesture):
    cmd_map = load_command_map()
    return cmd_map.get(gesture, "unknown")
