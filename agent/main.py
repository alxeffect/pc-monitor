import argparse
import socket
import ssl
import time

from agent.collector import collect_stats
from common.protocol import PORT, recv_message, send_message


def main():
    parser = argparse.ArgumentParser(description="Agent pc-monitor")
    parser.add_argument("--server", default="127.0.0.1", help="adres IP serwera")
    parser.add_argument("--password", required=True, help="hasło do serwera")
    parser.add_argument("--cert", default="certs/server.crt", help="certyfikat serwera")
    parser.add_argument("--name", help="Własna nazwa komputera (do testów - na przykład 'dwóch urządzeń' na jednym PC).")
    args = parser.parse_args()

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_REQUIRED
    try:
        context.load_verify_locations(args.cert)
    except FileNotFoundError:
        print(f"Nie znaleziono certyfikatu: {args.cert}")
        return

    try:
        while True:
            try:
                with socket.create_connection((args.server, PORT), timeout=5) as raw:
                    with context.wrap_socket(raw) as sock:
                        send_message(sock, {"type": "auth", "password": args.password})
                        reply = recv_message(sock.makefile("rb"))
                        if not reply or reply.get("type") != "auth_ok":
                            print("Serwer odrzucił logowanie (złe hasło?). Koniec.")
                            return
                        sock.settimeout(None)
                        print(f"Połączono z serwerem {args.server}:{PORT} (TLS)")
                        while True:
                            stats = collect_stats()
                            if args.name:
                                stats["hostname"] = args.name
                            send_message(sock, {"type": "stats", "data": stats})
                            time.sleep(1)
            except OSError as e:
                print(f"Brak połączenia ({e}). Ponawiam za 3 sekundy ....")
                time.sleep(3)
    except KeyboardInterrupt:
        print("Agent zatrzymany.")


if __name__ == "__main__":
    main()