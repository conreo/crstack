"""In-memory subscription store with optimistic locking."""
import copy


class NotFound(KeyError):
    pass


class StaleWrite(RuntimeError):
    pass


class SubscriptionStore:
    def __init__(self):
        self._rows = {}

    def create(self, sub_id, state="trialing"):
        self._rows[sub_id] = {"id": sub_id, "state": state, "failures": 0, "version": 1}
        return self.get(sub_id)

    def get(self, sub_id):
        try:
            return copy.deepcopy(self._rows[sub_id])
        except KeyError:
            raise NotFound(sub_id) from None

    def save(self, record):
        current = self.get(record["id"])
        if record["version"] != current["version"]:
            raise StaleWrite(f"{record['id']}: expected version {current['version']}, got {record['version']}")
        stored = copy.deepcopy(record)
        stored["version"] += 1
        self._rows[record["id"]] = stored
