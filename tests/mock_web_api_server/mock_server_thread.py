import asyncio
import logging
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from queue import Queue
from typing import Optional, Type, Union
from unittest import TestCase

logger = logging.getLogger(__name__)


class MockServerThread(threading.Thread):
    def __init__(
        self,
        test: TestCase,
        handler: Type[SimpleHTTPRequestHandler],
        queue: Optional[Union[Queue, asyncio.Queue]] = None,
    ):
        threading.Thread.__init__(self, daemon=True)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        if queue is not None:
            self.server.queue = queue
        self.port = self.server.server_address[1]
        test.port = self.port
        test.server_url = f"http://127.0.0.1:{self.port}"

    def run(self):
        try:
            self.server.serve_forever(0.05)
        finally:
            self.server.server_close()

    def stop(self):
        self.server.shutdown()
        self.join(timeout=5)
        if self.is_alive():
            logger.warning(f"Mock web API server thread on port {self.port} did not stop within 5s")
        if getattr(self.server, "queue", None) is not None:
            del self.server.queue
