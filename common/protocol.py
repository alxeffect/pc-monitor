import json

PORT = 9000


def send_message(sock, message):
    """Wysyła słownik jako jedną linię JSON. Dzięki temy mamy jedna wiadomość = jedna linia JSON."""
    data = json.dumps(message).encode("utf-8") + b"\n"
    sock.sendall(data)


def recv_message(reader):
    """Czeka na jedną linię i zwraca ją jako słownik. Gdy druga strona się rozłączyła, to wtedy już zwraca None."""
    line = reader.readline()
    if not line:
        return None
    return json.loads(line.decode("utf-8"))