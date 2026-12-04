import argparse

from common.protocol import PORT
from server.gui import run_gui
from server.network import start_server
from server.state import AgentRegistry
from server.storage import CsvWriter


def main():
    parser = argparse.ArgumentParser(description="Serwer pc-monitor")
    parser.add_argument("--password", required=True, help="hasło agentów")
    args = parser.parse_args()

    registry = AgentRegistry()
    writer = CsvWriter()

    try:
        start_server(args.password, registry, writer)
    except FileNotFoundError:
        print("Brak certyfikatu. Najpierw uruchom: python -m server.generate_cert")
        return
    except OSError as e:
        print(f"Nie można uruchomić serwera (port {PORT} zajęty?): {e}")
        return

    print(f"Serwer (TLS) nasłuchuje na porcie {PORT}. Zamknij okno, aby zakończyć.")
    run_gui(registry)


if __name__ == "__main__":
    main()