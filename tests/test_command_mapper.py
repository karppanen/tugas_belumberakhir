import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.control.command_mapper import load_command_map, get_command_for_gesture


def main():
    print("Testing CommandMapper...")

    cmd_map = load_command_map()
    print(f"Command map: {cmd_map}")

    gestures = ["open_palm", "fist", "thumb_up", "thumb_down", "two_fingers", "one_finger"]
    for g in gestures:
        cmd = get_command_for_gesture(g)
        print(f"  {g} -> {cmd}")

    print("Test command mapper selesai!")


if __name__ == "__main__":
    main()
