from __future__ import annotations
import threading

class RWLock:
    """A simple reader/writer lock.
    Writers are exclusive. Readers can share the lock.
    """
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._read_ready = threading.Condition(self._lock)
        self._readers = 0
        self._writers_waiting = 0
        self._writer = False

    def acquire_read(self) -> None:
        with self._lock:
            while self._writer or self._writers_waiting > 0:
                self._read_ready.wait()
            self._readers += 1

    def release_read(self) -> None:
        with self._lock:
            self._readers -= 1
            if self._readers == 0:
                self._read_ready.notify_all()

    def acquire_write(self) -> None:
        with self._lock:
            self._writers_waiting += 1
            while self._writer or self._readers > 0:
                self._read_ready.wait()
            self._writers_waiting -= 1
            self._writer = True

    def release_write(self) -> None:
        with self._lock:
            self._writer = False
            self._read_ready.notify_all()

    # Context managers
    def read_locked(self):
        class _Ctx:
            def __enter__(_self):
                self.acquire_read()
            def __exit__(_self, exc_type, exc, tb):
                self.release_read()
        return _Ctx()

    def write_locked(self):
        class _Ctx:
            def __enter__(_self):
                self.acquire_write()
            def __exit__(_self, exc_type, exc, tb):
                self.release_write()
        return _Ctx()
