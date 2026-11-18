import socket
import threading

from common.protocol import PORT, recv_message


def handle_client(conn, addr):
    """Obsługuje jednego agenta, a każdy z nich dostaje własny wątek."""
    print(f"[+] Połączono: {addr[0]}")
    reader = conn.makefile("rb")
    try:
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
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", PORT))
        server.listen()
        server.settimeout(1.0)
        print(f"Serwer nasłuchuje na porcie {PORT} (Ctrl+C aby zatrzymać)")
        try:
            while True:
                try:
                    conn, addr = server.accept()
                except socket.timeout:
                    continue
                threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        except KeyboardInterrupt:
            print("Serwer zatrzymany.")


if __name__ == "__main__":
    main()