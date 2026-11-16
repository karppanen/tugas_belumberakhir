from collections import Counter


class GestureBuffer:
    def __init__(self, buffer_size=5):
        if buffer_size < 1:
            raise ValueError("buffer_size must be positive")
        self.buffer_size = buffer_size
        self.buffer = []

    def add(self, gesture):
        self.buffer.append(gesture)
        if len(self.buffer) > self.buffer_size:
            self.buffer.pop(0)

    def get_recent(self):
        return list(self.buffer)

    def get_dominant(self):
        if not self.buffer:
            return None
        return Counter(self.buffer).most_common(1)[0][0]

    def is_uniform(self):
        if len(self.buffer) < self.buffer_size:
            return False
        return len(set(self.buffer)) == 1

    def clear(self):
        self.buffer.clear()
