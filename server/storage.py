import csv
import os
import time

DATA_DIR = "data"
SAVE_EVERY_S = 10
HEADER = ["time", "cpu_percent", "ram_percent", "disk_percent", "temperature"]


class CsvWriter:
    """Zapisuje historię pomiarów: jeden plik CSV na komputer."""

    def __init__(self):
        self._last_saved = {}
        os.makedirs(DATA_DIR, exist_ok=True)

    def save(self, data):
        name = data["hostname"]
        now = time.time()
        if now - self._last_saved.get(name, 0) < SAVE_EVERY_S:
            return
        self._last_saved[name] = now

        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        path = os.path.join(DATA_DIR, f"{safe_name}.csv")
        is_new = not os.path.exists(path)

        disks = data["disks"]
        disk_percent = max((d["percent"] for d in disks), default="")
        temp = data["temperature"] if data["temperature"] is not None else ""

        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow(HEADER)
            writer.writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                data["cpu_percent"],
                data["ram_percent"],
                disk_percent,
                temp,
            ])