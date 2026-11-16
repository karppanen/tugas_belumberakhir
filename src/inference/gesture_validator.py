import math
import time
from config.config import COMMAND_COOLDOWN


class GestureValidator:
    """Validation is read-only; cooldown begins after successful execution."""

    def __init__(self, confidence_threshold=0.80, stable_frames=5):
        if stable_frames < 1:
            raise ValueError("stable_frames must be positive")
        self.confidence_threshold = confidence_threshold
        self.stable_frames = stable_frames
        self.cooldown = COMMAND_COOLDOWN
        self.last_command_time = None

    def is_stable(self, recent_predictions):
        recent = recent_predictions[-self.stable_frames:]
        return len(recent) == self.stable_frames and recent[0] is not None and len(set(recent)) == 1

    _is_stable = is_stable

    def validate(self, gesture, confidence, recent_predictions):
        return bool(
            gesture is not None and math.isfinite(confidence)
            and self.confidence_threshold <= confidence <= 1.0
            and self.is_stable(recent_predictions)
            and recent_predictions[-1] == gesture and self._check_cooldown()
        )

    def _check_cooldown(self):
        return self.last_command_time is None or time.monotonic() - self.last_command_time >= self.cooldown

    def mark_executed(self):
        self.last_command_time = time.monotonic()

    def reset(self):
        self.last_command_time = None

    def set_cooldown(self, seconds):
        if seconds < 0:
            raise ValueError("Cooldown cannot be negative")
        self.cooldown = seconds
