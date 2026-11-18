import argparse
import hmac
import socket
import ssl
import threading

from common.protocol import PORT, recv_message, send_message


def handle_client(raw_conn, addr, context, password):
    """Obsługuje jednego agenta: TLS, logowanie, a potem już odbiór danych."""
    print(f"[+] Połączono: {addr[0]}")
    try:
        raw_conn.settimeout(5)
        conn = context.wrap_socket(raw_conn, server_side=True)
    except OSError as e:
        print(f"[!] Błąd TLS od {addr[0]}: {e}")
        raw_conn.close()
        return

    reader = conn.makefile("rb")
    try:
        msg = recv_message(reader)
        given = str(msg.get("password", "")) if msg and msg.get("type") == "auth" else ""
        if not hmac.compare_digest(given.encode(), password.encode()):
            send_message(conn, {"type": "auth_fail"})
            print(f"[!] Błędne hasło: {addr[0]}")
            return
        send_message(conn, {"type": "auth_ok"})
        conn.settimeout(None)

        while True:
            msg = recv_message(reader)
            if msg is None:
                break
            data = msg["data"]
            print(
                f"{data['hostname']} | CPU {data['cpu_percent']}% | "
                f"RAM {data['ram_percent']}% | procesów: {len(data['processes'])}"
            )
    except (OSError, ValueError):
        pass
    finally:
        conn.close()
        print(f"[-] Rozłączono: {addr[0]}")


def main():
    parser = argparse.ArgumentParser(description="Serwer pc-monitor")
    parser.add_argument("--password", required=True, help="hasło agentów")
    args = parser.parse_args()

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        context.load_cert_chain("certs/server.crt", "certs/server.key")
    except FileNotFoundError:
        print("Brak certyfikatu. Najpierw uruchom: python -m server.generate_cert")
        return

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", PORT))
        server.listen()
        server.settimeout(1.0)
        print(f"Serwer (TLS) nasłuchuje na porcie {PORT} (Ctrl+C aby zatrzymać).")
        try:
            while True:
                try:
                    conn, addr = server.accept()
                except socket.timeout:
                    continue
                threading.Thread(
                    target=handle_client, args=(conn, addr, context, args.password), daemon=True
                ).start()
        except KeyboardInterrupt:
            print("Serwer został zatrzymany.")


if __name__ == "__main__":
    main()