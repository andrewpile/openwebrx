from owrx.jsons import Encoder
import base64
import hashlib
import json
from multiprocessing import Pipe
import select
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime
from ssl import SSLWantReadError

import logging

logger = logging.getLogger(__name__)

OPCODE_CONTINUATION = 0x00
OPCODE_TEXT_MESSAGE = 0x01
OPCODE_BINARY_MESSAGE = 0x02
OPCODE_CLOSE = 0x08
OPCODE_PING = 0x09
OPCODE_PONG = 0x0A


class WebSocketException(IOError):
    pass


class ProtocolError(WebSocketException):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


class FrameParser(object):
    """Takes bytes as they arrive, and gives back complete messages as opcode and content."""

    # Clients only send commands and chat messages
    maxSize = 1024 * 1024

    def __init__(self):
        self.buffer = bytearray()
        self.opcode = None
        self.message = bytearray()

    def feed(self, data: bytes):
        self.buffer += data
        frame = self._nextFrame()
        while frame is not None:
            final, opcode, payload = frame
            if opcode >= OPCODE_CLOSE:
                # control frames may come in between the parts of a message
                yield opcode, payload
            else:
                if (opcode == OPCODE_CONTINUATION) != (self.opcode is not None):
                    raise ProtocolError(1002, "unexpected part of a message")
                if self.opcode is None:
                    self.opcode = opcode
                self.message += payload
                if len(self.message) > self.maxSize:
                    raise ProtocolError(1009, "message is too long")
                if final:
                    message = self.opcode, bytes(self.message)
                    self.opcode = None
                    self.message = bytearray()
                    yield message
            frame = self._nextFrame()

    def _nextFrame(self):
        if len(self.buffer) < 2:
            return None
        start = 2
        length = self.buffer[1] & 0x7F
        if length >= 126:
            start += 2 if length == 126 else 8
            if len(self.buffer) < start:
                return None
            length = int.from_bytes(self.buffer[2:start], "big")
        if length > self.maxSize:
            raise ProtocolError(1009, "message is too long")
        key = None
        if self.buffer[1] & 0x80:
            key = self.buffer[start:start + 4]
            start += 4
        if len(self.buffer) < start + length:
            return None
        final, opcode = self.buffer[0] & 0x80 != 0, self.buffer[0] & 0x0F
        payload = bytes(self.buffer[start:start + length])
        del self.buffer[:start + length]
        if key is not None:
            mask = (key * (length // 4 + 1))[:length]
            payload = (int.from_bytes(payload, "big") ^ int.from_bytes(mask, "big")).to_bytes(length, "big")
        return final, opcode, payload


class Handler(ABC):
    # Seconds a connection may stay with this handler, None for as long as it likes
    timeout = None

    @abstractmethod
    def handleTextMessage(self, connection, message: str):
        pass

    @abstractmethod
    def handleBinaryMessage(self, connection, data: bytes):
        pass

    @abstractmethod
    def handleClose(self):
        pass


class WebSocketConnection(object):
    connections = []

    # Seconds of silence until asking the other side for a sign of life, and to wait for it
    pingInterval = 30
    pingTimeout = 30
    # Seconds between checks of these
    checkInterval = 15

    @staticmethod
    def closeAll():
        for c in WebSocketConnection.connections:
            try:
                c.close()
            except:
                logger.exception("exception while shutting down websocket connections")

    def __init__(self, handler, messageHandler: Handler):
        self.startTime = datetime.now()
        self.handler = handler
        self.messageHandler = None
        self.setMessageHandler(messageHandler)
        (self.interruptPipeRecv, self.interruptPipeSend) = Pipe(duplex=False)
        self.open = True
        self.socketError = False
        self.closeCode = 1000
        self.sendLock = threading.Lock()

        headers = {key.lower(): value for key, value in self.handler.headers.items()}
        if "upgrade" not in headers:
            raise WebSocketException("Upgrade header not found")
        if headers["upgrade"].lower() != "websocket":
            raise WebSocketException("Upgrade header does not contain expected value")
        if "sec-websocket-key" not in headers:
            raise WebSocketException("Websocket key not provided")

        self.handler.connection.setblocking(0)
        ws_key = headers["sec-websocket-key"]
        shakey = hashlib.sha1()
        shakey.update("{ws_key}258EAFA5-E914-47DA-95CA-C5AB0DC85B11".format(ws_key=ws_key).encode())
        ws_key_toreturn = base64.b64encode(shakey.digest())
        self.handler.wfile.write(
            "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {0}\r\nCQ-CQ-de: HA5KFU\r\n\r\n".format(
                ws_key_toreturn.decode()
            ).encode()
        )
        self.handler.responseStarted = True

    def setMessageHandler(self, messageHandler: Handler):
        self.messageHandler = messageHandler

    def get_header(self, size, opcode):
        # all messages are sent as a single unmasked frame
        first = bytes([0b10000000 | (opcode & 0x0F)])
        if size > 0xFFFF:
            return first + bytes([127]) + size.to_bytes(8, "big")
        elif size > 125:
            return first + bytes([126]) + size.to_bytes(2, "big")
        else:
            return first + bytes([size])

    def send(self, data):
        # convenience
        if type(data) == dict:
            # allow_nan = False disallows NaN and Infinty to be encoded. Browser JSON will not parse them anyway.
            data = json.dumps(data, allow_nan=False, cls=Encoder)

        # string-type messages are sent as text frames
        if type(data) == str:
            data = data.encode("utf-8")
            data_to_send = self.get_header(len(data), OPCODE_TEXT_MESSAGE) + data
        # anything else as binary
        else:
            header = self.get_header(len(data), OPCODE_BINARY_MESSAGE)
            data_to_send = header + data

        return self._sendBytes(data_to_send)

    def _sendBytes(self, data_to_send):
        def chunks(input, n):
            """Yield successive n-sized chunks from input."""
            for i in range(0, len(input), n):
                yield input[i: i + n]

        with self.sendLock:
            if self.socketError:
                logger.warning("_sendBytes() after socket error, ignoring")
            else:
                try:
                    for chunk in chunks(data_to_send, 1024):
                        (_, write, _) = select.select([], [self.handler.wfile], [], 10)
                        if self.handler.wfile in write:
                            written = self.handler.wfile.write(chunk)
                            if written != len(chunk):
                                logger.error("incomplete write! closing socket!")
                                self.close(socketError=True)
                                break
                        else:
                            logger.debug("socket not returned from select; closing")
                            self.close(socketError=True)
                            break
                # these exception happen when the socket is closed
                except OSError:
                    logger.exception("OSError while writing data")
                    self.close(socketError=True)
                except ValueError:
                    logger.exception("ValueError while writing data")
                    self.close(socketError=True)

        # if socked closed, we failed to send
        return self.open

    def interrupt(self):
        if self.interruptPipeSend is None:
            logger.debug("interrupt with closed pipe")
            return
        self.interruptPipeSend.send(bytes(0x00))

    def handle(self):
        WebSocketConnection.connections.append(self)
        try:
            self.read_loop()
        finally:
            logger.debug("websocket loop ended; shutting down")

            self.messageHandler.handleClose()

            if self.socketError:
                logger.debug("websocket closed in error, skipping close frame")
            else:
                logger.debug("websocket loop ended; sending close frame")

                self._sendBytes(self.get_header(2, OPCODE_CLOSE) + self.closeCode.to_bytes(2, "big"))

            try:
                WebSocketConnection.connections.remove(self)
            except ValueError:
                pass

    def _receive(self):
        """Bytes that have arrived, or None if there are none. Empty once the other side is gone."""
        try:
            return self.handler.connection.recv(65536)
        except (BlockingIOError, SSLWantReadError):
            return None

    def read_loop(self):
        parser = FrameParser()
        lastReceived = time.monotonic()
        lastPing = None
        self.open = True
        try:
            # the client may already have sent something along with its request
            self._handleMessages(parser.feed(self._readBuffered()))
            while self.open:
                (read, _, _) = select.select([self.interruptPipeRecv, self.handler.connection], [], [], self.checkInterval)
                now = time.monotonic()
                if self.handler.connection in read:
                    lastReceived = now
                    lastPing = None
                    data = self._receive()
                    while data and self.open:
                        self._handleMessages(parser.feed(data))
                        data = self._receive()
                    if data == b"":
                        logger.debug("other side closed the connection")
                        self.socketError = True
                        self.open = False
                elif lastPing is not None:
                    # anything received would have counted as an answer
                    if now - lastPing >= self.pingTimeout:
                        logger.debug("no answer to ping; closing connection")
                        self.socketError = True
                        self.open = False
                elif now - lastReceived >= self.pingInterval:
                    lastPing = now
                    self._sendBytes(self.get_header(0, OPCODE_PING))
                timeout = self.messageHandler.timeout
                if timeout is not None and (datetime.now() - self.startTime).total_seconds() > timeout:
                    logger.debug("no handshake on websocket; closing connection")
                    self.open = False
        except ProtocolError as e:
            logger.warning("closing websocket connection: %s", e)
            self.closeCode = e.code
        except OSError:
            logger.exception("OSError while reading data; closing connection")
            self.socketError = True
        finally:
            self.open = False
            self._closeInterruptPipe()

    def _readBuffered(self):
        try:
            data = self.handler.rfile.peek()
            return self.handler.rfile.read(len(data)) if data else b""
        except SSLWantReadError:
            return b""

    def _handleMessages(self, messages):
        for opcode, data in messages:
            if opcode == OPCODE_TEXT_MESSAGE:
                try:
                    message = data.decode("utf-8")
                except UnicodeDecodeError:
                    raise ProtocolError(1007, "text is not UTF-8")
                try:
                    self.messageHandler.handleTextMessage(self, message)
                except Exception:
                    logger.exception("Exception in websocket handler handleTextMessage()")
            elif opcode == OPCODE_BINARY_MESSAGE:
                try:
                    self.messageHandler.handleBinaryMessage(self, data)
                except Exception:
                    logger.exception("Exception in websocket handler handleBinaryMessage()")
            elif opcode == OPCODE_PING:
                self._sendBytes(self.get_header(len(data), OPCODE_PONG) + data)
            elif opcode == OPCODE_PONG:
                # receiving anything postpones the next ping, there's nothing else to do here.
                pass
            elif opcode == OPCODE_CLOSE:
                logger.debug("websocket close frame received; closing connection")
                self.open = False
            else:
                logger.warning("unsupported opcode: {0}".format(opcode))
            if not self.open:
                return

    def _closeInterruptPipe(self):
        self.interruptPipeSend.close()
        self.interruptPipeSend = None
        # drain messages left in the queue so that the queue can be successfully closed
        # this is necessary since python keeps the file descriptors open otherwise
        try:
            while True:
                self.interruptPipeRecv.recv()
        except EOFError:
            pass
        self.interruptPipeRecv.close()
        self.interruptPipeRecv = None

    def close(self, socketError: bool = False):
        # only set flag if it is True
        if socketError:
            self.socketError = True
        if not self.open:
            return
        self.open = False
        self.interrupt()
