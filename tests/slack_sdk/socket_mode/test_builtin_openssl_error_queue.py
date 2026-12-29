import datetime
import logging
import os
import socket
import ssl
import struct
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from slack_sdk.socket_mode.builtin.connection import Connection, ConnectionState
from slack_sdk.socket_mode.builtin.internals import _clear_openssl_error_queue


def _write_self_signed_certificate(directory: str):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.datetime.now(datetime.timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    certfile = os.path.join(directory, "cert.pem")
    keyfile = os.path.join(directory, "key.pem")
    with open(certfile, "wb") as f:
        f.write(certificate.public_bytes(serialization.Encoding.PEM))
    with open(keyfile, "wb") as f:
        f.write(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
    return certfile, keyfile


class LoopbackTLSServer:
    def __init__(self, certfile: str, keyfile: str):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certfile, keyfile)
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.accepted: Queue = Queue()
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                raw, _ = self.listener.accept()
            except OSError:
                return
            tls = self.context.wrap_socket(raw, server_side=True)
            tls.sendall(b"ready")
            self.accepted.put(tls)

    def connect(self):
        client_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        client_context.check_hostname = False
        client_context.verify_mode = ssl.CERT_NONE
        client = client_context.wrap_socket(
            socket.create_connection(self.listener.getsockname()), server_hostname="localhost"
        )
        client.settimeout(0.5)
        self._wait_until_ready(client)
        return client, self.accepted.get(timeout=5)

    @staticmethod
    def _wait_until_ready(client: ssl.SSLSocket):
        received = b""
        while received != b"ready":
            received += client.recv(5 - len(received))

    def close(self):
        self.listener.close()


def _reset(server_side: ssl.SSLSocket):
    server_side.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    server_side.close()


def _read_until_error(client: ssl.SSLSocket):
    for _ in range(5):
        try:
            client.recv(1024)
        except OSError:
            return


class TestBuiltinOpenSSLErrorQueue(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.server = LoopbackTLSServer(*_write_self_signed_certificate(self.directory.name))
        self.receive_thread = ThreadPoolExecutor(max_workers=1)

    def tearDown(self):
        self.receive_thread.shutdown()
        self.server.close()
        self.directory.cleanup()

    def on_receive_thread(self, fn):
        return self.receive_thread.submit(fn).result(timeout=10)

    def connect(self):
        client, server_side = self.server.connect()
        self.addCleanup(client.close)
        self.addCleanup(server_side.close)
        return client, server_side

    def test_clearing_the_error_queue_heals_a_receive_thread_poisoned_by_a_reset(self):
        dropped, dropped_server_side = self.connect()
        _reset(dropped_server_side)
        self.on_receive_thread(lambda: _read_until_error(dropped))
        healthy, _ = self.connect()

        def stale_error_from_healthy():
            try:
                healthy.recv(1024)
            except socket.timeout:
                return None
            except OSError as e:
                return e
            return None

        stale_error = self.on_receive_thread(stale_error_from_healthy)
        if stale_error is None:
            self.skipTest("The reset left no stale OpenSSL error on this receive thread")

        self.on_receive_thread(_clear_openssl_error_queue)

        self.assertIsNone(self.on_receive_thread(stale_error_from_healthy))

    def test_run_until_completion_clears_the_openssl_error_queue_first(self):
        connection = Connection(url="wss://localhost/link", logger=logging.getLogger(__name__))
        state = ConnectionState()
        state.terminated = True
        with patch(
            "slack_sdk.socket_mode.builtin.connection._clear_openssl_error_queue",
            wraps=_clear_openssl_error_queue,
        ) as clear:
            connection.run_until_completion(state)
        clear.assert_called_once_with()
