import sys
import time

from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QHeaderView, QLabel,
    QMainWindow, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

COMPUTER_COLUMNS = ["Status", "Komputer", "System", "CPU %", "RAM %", "Dysk %",
                    "Pobieranie KB/s", "Wysyłanie KB/s", "Temp °C"]
PROCESS_COLUMNS = ["PID", "Nazwa", "Pamięć MB"]


def fmt(value):
    """Zamienia None na 'N/A', resztę na tekst."""
    return "N/A" if value is None else str(value)


def make_table(columns):
    """Tworzy tabelę tylko do odczytu z zaznaczaniem całych wierszy."""
    table = QTableWidget(0, len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


class Charts(FigureCanvasQTAgg):
    """Dwa wykresy obok siebie: CPU/RAM oraz sieć, z ostatnich ok. 5 minut."""

    def __init__(self):
        figure = Figure(figsize=(8, 3), tight_layout=True)
        super().__init__(figure)
        self.ax_load = figure.add_subplot(1, 2, 1)
        self.ax_net = figure.add_subplot(1, 2, 2)

    def show_history(self, history):
        now = time.time()
        x = [p[0] - now for p in history]

        self.ax_load.clear()
        self.ax_load.set_title("CPU i RAM [%]")
        self.ax_load.set_ylim(0, 100)
        self.ax_load.set_xlabel("sekundy temu")
        self.ax_load.plot(x, [p[1] for p in history], label="CPU")
        self.ax_load.plot(x, [p[2] for p in history], label="RAM")

        self.ax_net.clear()
        self.ax_net.set_title("Sieć [KB/s]")
        self.ax_net.set_xlabel("sekundy temu")
        self.ax_net.plot(x, [p[3] for p in history], label="Pobieranie")
        self.ax_net.plot(x, [p[4] for p in history], label="Wysyłanie")

        if history:
            self.ax_load.legend(loc="upper left")
            self.ax_net.legend(loc="upper left")
        self.draw()


class MainWindow(QMainWindow):
    def __init__(self, registry):
        super().__init__()
        self.registry = registry
        self.agents = []
        self.selected = None

        self.setWindowTitle("pc-monitor - serwer")
        self.resize(1100, 900)

        self.computers = make_table(COMPUTER_COLUMNS)
        self.computers.itemSelectionChanged.connect(self.on_select)

        self.details = QLabel("Wybierz komputer z listy.")
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setWordWrap(True)

        self.processes = make_table(PROCESS_COLUMNS)
        self.charts = Charts()

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Komputery"))
        layout.addWidget(self.computers, 1)
        layout.addWidget(self.details)
        layout.addWidget(self.charts, 2)
        layout.addWidget(QLabel("Procesy (50 największych wg pamięci)"))
        layout.addWidget(self.processes, 2)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

    def refresh(self):
        """Wczytuje stan z rejestru i wypełnia tabelę komputerów."""
        self.agents = sorted(self.registry.snapshot(), key=lambda a: a["hostname"])
        self.computers.blockSignals(True)
        self.computers.setRowCount(len(self.agents))
        for row, agent in enumerate(self.agents):
            d = agent["data"]
            values = [
                "ONLINE" if agent["online"] else "OFFLINE",
                agent["hostname"], d["os"], d["cpu_percent"], d["ram_percent"],
                fmt(d["system_disk_percent"]), d["net_down_kbs"], d["net_up_kbs"],
                fmt(d["temperature"]),
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setForeground(QColor("green" if agent["online"] else "red"))
                self.computers.setItem(row, col, item)
            if agent["hostname"] == self.selected:
                self.computers.selectRow(row)
        self.computers.blockSignals(False)
        self.show_details()

    def on_select(self):
        """Użytkownik kliknął wiersz: zapamiętujemy wybrany komputer."""
        row = self.computers.currentRow()
        if 0 <= row < len(self.agents):
            self.selected = self.agents[row]["hostname"]
            self.show_details()

    def show_details(self):
        """Pokazuje szczegóły i procesy wybranego komputera."""
        agent = next((a for a in self.agents if a["hostname"] == self.selected), None)
        if agent is None:
            self.details.setText("Wybierz komputer z listy.")
            self.processes.setRowCount(0)
            self.charts.show_history([])
            return

        d = agent["data"]
        hours, minutes = divmod(d["uptime_s"] // 60, 60)
        disks = ", ".join(
            f"{x['name']} {x['used_gb']}/{x['total_gb']} GB ({x['percent']}%)" for x in d["disks"]
        )
        self.details.setText(
            f"{agent['hostname']} | IP: {d['ip']} | rdzenie: {d['cpu_cores']} | "
            f"RAM: {d['ram_used_gb']}/{d['ram_total_gb']} GB | uptime: {hours} h {minutes} min\n"
            f"Dyski: {disks}"
        )

        procs = d["processes"]
        self.processes.setRowCount(len(procs))
        for row, p in enumerate(procs):
            for col, value in enumerate([p["pid"], p["name"], p["memory_mb"]]):
                self.processes.setItem(row, col, QTableWidgetItem(str(value)))
        self.charts.show_history(self.registry.history(self.selected))


def run_gui(registry):
    app = QApplication(sys.argv)
    window = MainWindow(registry)
    window.show()
    sys.exit(app.exec())