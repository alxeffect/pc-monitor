import hmac
import socket
import ssl
import threading

from common.protocol import PORT, recv_message, send_message


def handle_client(raw_conn, addr, context, password, registry, writer):
    """Obsługuje jednego agenta: TLS, logowanie, potem odbiór danych."""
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
            registry.update(msg["data"])
            writer.save(msg["data"])
    except (OSError, ValueError, KeyError):
        pass
    finally:
        conn.close()
        print(f"[-] Rozłączono: {addr[0]}")


def accept_loop(server, context, password, registry, writer):
    """Przyjmuje nowych agentów; każdy dostaje własny wątek."""
    while True:
        try:
            conn, addr = server.accept()
        except OSError:
            return
        threading.Thread(
            target=handle_client,
            args=(conn, addr, context, password, registry, writer),
            daemon=True,
        ).start()


def start_server(password, registry, writer):
    """Wczytuje certyfikat, otwiera port i uruchamia nasłuch w wątku w tle.

    Rzuca FileNotFoundError (brak certyfikatu) albo OSError (port zajęty)."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain("certs/server.crt", "certs/server.key")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", PORT))
    server.listen()

    threading.Thread(
        target=accept_loop, args=(server, context, password, registry, writer), daemon=True
    ).start()