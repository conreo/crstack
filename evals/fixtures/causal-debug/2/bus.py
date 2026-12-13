"""In-process stand-in for the ledger topic; mirrors the broker's delivery behaviour."""
import queue
import random


class Bus:
    def __init__(self, seed, late_rate=0.05, redeliver_rate=0.003):
        self._rng = random.Random(seed)
        self._late_rate = late_rate
        self._redeliver_rate = redeliver_rate
        self._held = []
        self.queue = queue.Queue()

    def publish(self, message):
        roll = self._rng.random()
        if roll < self._late_rate:
            self._held.append(message)
            return
        self.queue.put(message)
        self._release()
        if roll > 1 - self._redeliver_rate:
            self._held.append(dict(message))

    def _release(self):
        while self._held:
            self.queue.put(self._held.pop(0))

    def close(self):
        self._release()
        self.queue.put(None)
