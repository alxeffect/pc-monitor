import threading
import time

OFFLINE_AFTER_S = 10


class AgentRegistry:
    """Pamięć serwera: ostatnie dane każdego agenta i czas ostatniego kontaktu."""

    def __init__(self):
        self._agents = {}
        self._lock = threading.Lock()

    def update(self, data):
        with self._lock:
            self._agents[data["hostname"]] = {"data": data, "last_seen": time.time()}

    def snapshot(self):
        """Zwraca listę agentów z informacją, czy są online."""
        now = time.time()
        with self._lock:
            return [
                {
                    "hostname": name,
                    "data": entry["data"],
                    "online": now - entry["last_seen"] < OFFLINE_AFTER_S,
                }
                for name, entry in self._agents.items()
            ]