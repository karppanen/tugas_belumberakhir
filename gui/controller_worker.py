from threading import Event, Lock
from time import monotonic
from PySide6.QtCore import QThread, Signal
from src.inference.realtime_engine import RealtimeEngine


class MediaCommandRequest:
    def __init__(self, command):
        self.command = command
        self.done = Event()
        self.accepted = False
        self.cancelled = False


class CommandBridge:
    """Send reliable commands to the GUI; acknowledge only after GUI dispatch."""
    def __init__(self, worker):
        self.worker = worker

    def execute(self, command):
        request = MediaCommandRequest(command)
        self.worker.command_requested.emit(request)
        deadline = monotonic() + 2
        while not request.done.wait(.02):
            if self.worker.isInterruptionRequested() or not self.worker.enabled.is_set() or monotonic() > deadline:
                request.cancelled = True
                return False
        return request.accepted


class ControllerWorker(QThread):
    ready = Signal(bool, str)
    failed = Signal(str)
    command_requested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.enabled = Event()
        self._lock = Lock()
        self._latest = None

    def set_enabled(self, enabled):
        if enabled:
            self.enabled.set()
        else:
            self.enabled.clear()

    def take_result(self):
        with self._lock:
            result, self._latest = self._latest, None
            return result

    def run(self):
        engine = None
        try:
            engine = RealtimeEngine(controller=CommandBridge(self))
            engine.command_allowed = lambda: self.enabled.is_set() and not self.isInterruptionRequested()
            if self.isInterruptionRequested():
                return
            if not engine.start():
                raise RuntimeError("Kamera tidak dapat dibuka. Periksa koneksi atau aplikasi lain yang memakai kamera.")
            self.ready.emit(engine.predictor.model is not None, engine.predictor.error)
            while not self.isInterruptionRequested():
                engine.set_controller_enabled(self.enabled.is_set())
                result = engine.process_frame()
                if result and result.get("controller_error"):
                    self.enabled.clear()
                with self._lock:
                    pending = self._latest
                    if pending and pending.get("command") and result and not result.get("command"):
                        result["command"] = pending["command"]
                    if pending and pending.get("controller_error") and result:
                        result["controller_error"] = True
                    self._latest = result
                self.msleep(10)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if engine is not None:
                engine.stop()
