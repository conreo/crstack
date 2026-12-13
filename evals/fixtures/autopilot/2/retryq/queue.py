"""In-memory queue of jobs that are waiting to be retried."""
from .backoff import delay_for


class RetryQueue:
    def __init__(self) -> None:
        self._waiting: list[tuple] = []

    def schedule_retry(self, job_id: str, attempt: int, now: float) -> float:
        """Queue `job_id` for its next attempt and return the time it is due."""
        due = now + delay_for(attempt)
        self._add(due, job_id)
        return due

    def pop_due(self, now: float) -> list[str]:
        """Remove and return the jobs whose time has come, earliest first."""
        ready = sorted(entry for entry in self._waiting if entry[0] <= now)
        self._waiting = [entry for entry in self._waiting if entry[0] > now]
        return [job_id for _, job_id in ready]

    def __len__(self) -> int:
        return len(self._waiting)

    def _add(self, due, job_id: str) -> None:
        self._waiting.append((due, job_id))
