import argparse
import socket
import time

from agent.collector import collect_stats
from common.protocol import PORT, send_message


def main():
    parser = argparse.ArgumentParser(description="Agent pc-monitor")
    parser.add_argument("--server", default="127.0.0.1", help="adres IP serwera")
    args = parser.parse_args()

    try:
        while True:
            try:
                with socket.create_connection((args.server, PORT), timeout=5) as sock:
                    sock.settimeout(None)
                    print(f"Połączono z serwerem {args.server}:{PORT}")
                    while True:
                        send_message(sock, {"type": "stats", "data": collect_stats()})
                        time.sleep(1)
            except OSError as e:
                print(f"Brak połączenia ({e}). Ponawiam za 3 sekundy ....")
                time.sleep(3)
    except KeyboardInterrupt:
        print("Agent zatrzymany.")


if __name__ == "__main__":
    main()