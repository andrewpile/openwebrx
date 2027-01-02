from owrx.controllers.template import WebpageController
from owrx.config import Config
from urllib.parse import parse_qs, urlencode
from http.cookies import SimpleCookie
from owrx.users import UserList
from datetime import datetime, timedelta, timezone

import re
import secrets
import ssl
import threading

import logging

logger = logging.getLogger(__name__)


def localTarget(ref: str = None) -> str:
    """Where to go after logging in: a page of this receiver, whatever the link says."""
    path = "" if ref is None else ref.lstrip("/")
    # browsers read "\\" as "/" and skip control characters
    if not path or re.search(r"[^!-~]|\\", path):
        return "/settings"
    return "/" + path


class LoginThrottle(object):
    """Makes an address wait once it got too many passwords wrong."""

    maxFailures = 10
    period = timedelta(minutes=10)

    def __init__(self):
        self.failures = {}
        self.lock = threading.Lock()

    def _recent(self, ip):
        since = datetime.now(timezone.utc) - self.period
        return [t for t in self.failures.get(ip, []) if t > since]

    def allowAttempt(self, ip) -> bool:
        """Counts as a failure until clear() is called, so that attempts at the same time count too."""
        with self.lock:
            self.failures = {k: self._recent(k) for k in self.failures if self._recent(k)}
            attempts = self.failures.setdefault(ip, [])
            if len(attempts) >= self.maxFailures:
                return False
            attempts.append(datetime.now(timezone.utc))
            return True

    def clear(self, ip):
        with self.lock:
            self.failures.pop(ip, None)


class SessionStorage(object):
    sharedInstance = None
    creationLock = threading.Lock()
    sessionLifetime = timedelta(hours=6)

    @staticmethod
    def getSharedInstance():
        with SessionStorage.creationLock:
            if SessionStorage.sharedInstance is None:
                SessionStorage.sharedInstance = SessionStorage()
        return SessionStorage.sharedInstance

    def __init__(self):
        self.sessions = {}
        self.lock = threading.Lock()

    def startSession(self, data):
        now = datetime.now(timezone.utc)
        key = secrets.token_urlsafe(32)
        with self.lock:
            self.sessions = {k: v for k, v in self.sessions.items() if v[0] >= now}
            self.sessions[key] = now + SessionStorage.sessionLifetime, data
        return key

    def getSession(self, key):
        expires, data = self.sessions.get(key, (None, None))
        if data is None:
            return None
        if expires < datetime.now(timezone.utc):
            self.dropSession(key)
            return None
        return data

    def updateSession(self, key, data):
        expires = datetime.now(timezone.utc) + SessionStorage.sessionLifetime
        with self.lock:
            self.sessions[key] = expires, data

    def dropSession(self, key):
        with self.lock:
            self.sessions.pop(key, None)


class SessionController(WebpageController):
    throttle = LoginThrottle()

    def loginAction(self):
        if self.request.isLocal() or Config.get()["allow_remote_config"]:
            self.serve_template("login.html", **self.template_variables())
        else:
            self.send_response("access forbidden", code=403)

    def processLoginAction(self):
        if not self.request.isLocal() and not Config.get()["allow_remote_config"]:
            self.send_response("access forbidden", code=403)
            return
        if not self.throttle.allowAttempt(self.request.ip):
            self.send_response("too many failed logins, please try again later", code=429)
            return

        data = parse_qs(self.get_body().decode("utf-8"))
        data = {k: v[0] for k, v in data.items()}
        target = localTarget(self.request.query.get("ref", [None])[0])
        user = UserList.getSharedInstance().authenticate(data.get("user", ""), data.get("password", ""))
        if user is None:
            logger.warning("Failed login from %s", self.request.ip)
            self.send_redirect("{}login?{}".format(self.get_document_root(), urlencode({"ref": target})))
            return

        self.throttle.clear(self.request.ip)
        cookie = SimpleCookie()
        cookie["owrx-session"] = SessionStorage.getSharedInstance().startSession(
            {"user": user.name, "password": user.password.toJson()}
        )
        cookie["owrx-session"]["httponly"] = True
        cookie["owrx-session"]["samesite"] = "Lax"
        if isinstance(self.handler.connection, ssl.SSLSocket):
            cookie["owrx-session"]["secure"] = True
        if user.must_change_password:
            # force password change
            target = "/pwchange?{0}".format(urlencode({"ref": target}))
        self.set_response_cookies(cookie)
        self.send_redirect(target)

    def logoutAction(self):
        if not self.request.isLocal() and not Config.get()["allow_remote_config"]:
            self.send_response("access forbidden", code=403)
            return
        # invalidate the session on the server side
        if "owrx-session" in self.request.cookies:
            key = self.request.cookies["owrx-session"].value
            SessionStorage.getSharedInstance().dropSession(key)
        # expire the session cookie in the browser
        cookie = SimpleCookie()
        cookie["owrx-session"] = ""
        cookie["owrx-session"]["expires"] = "Thu, 01 Jan 1970 00:00:00 GMT"
        cookie["owrx-session"]["max-age"] = 0
        self.set_response_cookies(cookie)
        # redirect back to login page
        self.send_redirect("/login")
