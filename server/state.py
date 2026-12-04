import threading
import time
from collections import deque

OFFLINE_AFTER_S = 10
HISTORY_LEN = 150  # około 5 minut, a pomiar co około 2 s


class AgentRegistry:
    """Pamięć serwera: ostatnie dane każdego agenta i czas ostatniego kontaktu."""

    def __init__(self):
        self._agents = {}
        self._lock = threading.Lock()

    def update(self, data):
        with self._lock:
            entry = self._agents.setdefault(
                data["hostname"], {"history": deque(maxlen=HISTORY_LEN)}
            )
            entry["data"] = data
            entry["last_seen"] = time.time()
            entry["history"].append((
                time.time(), data["cpu_percent"], data["ram_percent"],
                data["net_down_kbs"], data["net_up_kbs"],
            ))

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

    def history(self, hostname):
        """Zwraca listę pomiarów (czas, cpu, ram, pobieranie, wysyłanie) danego komputera."""
        with self._lock:
            entry = self._agents.get(hostname)
            return list(entry["history"]) if entry else []