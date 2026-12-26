"""
Stands in for an SDR connector: serves samples on one port, and logs what arrives on the control port.
Arguments: data port, control port, log file, and optionally "deaf" to never open the ports
"""
import os
import socket
import sys
import threading
import time


def log(line):
    with open(sys.argv[3], "a") as f:
        f.write(line + "\n")


def serve(port, handler):
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", port))
    server.listen()
    while True:
        threading.Thread(target=handler, args=(server.accept()[0],), daemon=True).start()


def samples(connection):
    try:
        while True:
            connection.sendall(b"\0" * 8000)
            time.sleep(0.01)
    except OSError:
        pass


def control(connection):
    for line in connection.makefile():
        log("control " + line.strip())


log("started {}".format(os.getpid()))
if "deaf" not in sys.argv:
    threading.Thread(target=serve, args=(int(sys.argv[2]), control), daemon=True).start()
    threading.Thread(target=serve, args=(int(sys.argv[1]), samples), daemon=True).start()
while True:
    time.sleep(1)
