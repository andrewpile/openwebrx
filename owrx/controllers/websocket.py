from . import Controller, RequestError
from owrx.client import ClientRegistry
from owrx.config import Config
from owrx.websocket import WebSocketConnection
from owrx.connection import HandshakeMessageHandler

import logging

logger = logging.getLogger(__name__)


class WebSocketController(Controller):
    # Every connection takes a thread and some of the 1024 files that select() can handle
    maxConnections = 200

    def indexAction(self):
        registry = ClientRegistry.getSharedInstance()
        ip = registry.getIp(self.handler)
        connections = [registry.getIp(c.handler) for c in list(WebSocketConnection.connections)]
        # An open page has one connection, the map and the receiver count separately
        if registry.isBanned(self.handler):
            raise RequestError("address is banned", 403)
        if len(connections) >= max(self.maxConnections, 2 * Config.get()["max_clients"]) \
                or connections.count(ip) >= 2 * Config.get()["max_clients_per_ip"]:
            logger.warning("too many websocket connections, turning away %s", ip)
            raise RequestError("too many connections", 503)
        conn = WebSocketConnection(self.handler, HandshakeMessageHandler())
        # enter read loop
        conn.handle()
