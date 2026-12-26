from datetime import datetime, timezone
import json


class RequestError(Exception):
    """The request cannot be answered because of what it says. Gets sent back with this status."""

    def __init__(self, message: str, code: int = 400):
        super().__init__(message)
        self.code = code


class BodySizeError(RequestError):
    def __init__(self):
        super().__init__("HTTP body exceeds maximum allowed size", 413)


class Controller(object):
    def __init__(self, handler, request, options):
        self.handler = handler
        self.request = request
        self.options = options
        self.responseCookies = None

    def send_response(
        self, content, code=200, content_type="text/html", last_modified: datetime = None, max_age=None, headers=None
    ):
        self.handler.send_response(code)
        if headers is None:
            headers = {}
        if content_type is not None:
            headers["Content-Type"] = content_type
            if content_type.startswith("text/"):
                headers["Content-Type"] += "; charset=utf-8"
        if last_modified is not None:
            headers["Last-Modified"] = last_modified.astimezone(tz=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
        if max_age is not None:
            headers["Cache-Control"] = "max-age={0}".format(max_age)
        for key, value in headers.items():
            self.handler.send_header(key, value)
        if self.responseCookies is not None:
            self.handler.send_header("Set-Cookie", self.responseCookies.output(header=""))
        self.handler.end_headers()
        if isinstance(content, str):
            content = content.encode()
        while len(content):
            try:
                w = self.handler.wfile.write(content)
                content = content[w:]
            except BrokenPipeError:
                break

    def send_redirect(self, location, code=303):
        self.handler.send_response(code)
        if self.responseCookies is not None:
            self.handler.send_header("Set-Cookie", self.responseCookies.output(header=""))
        self.handler.send_header("Location", location)
        self.handler.end_headers()

    def set_response_cookies(self, cookies):
        self.responseCookies = cookies

    def get_body(self, max_size=2 * 1024 * 1024):
        length = self.handler.headers.get("Content-Length", "")
        if not length.isdecimal():
            raise RequestError("length of HTTP body is missing", 411)
        if int(length) > max_size:
            raise BodySizeError()
        return self.handler.rfile.read(int(length))

    def read_json(self):
        try:
            return json.loads(self.get_body().decode("utf-8"))
        except ValueError:
            raise RequestError("HTTP body is not JSON")

    def send_json(self, content, code=200, **options):
        self.send_response(json.dumps(content), code=code, content_type="application/json", **options)

    def handle_request(self):
        action = "indexAction"
        if "action" in self.options:
            action = self.options["action"]
        getattr(self, action)()
