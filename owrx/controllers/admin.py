from owrx.config import Config
from owrx.controllers.session import SessionStorage
from owrx.users import UserList
from urllib import parse
from http.cookies import SimpleCookie

import logging

logger = logging.getLogger(__name__)


class Authentication(object):
    def getUser(self, request):
        if "owrx-session" not in request.cookies:
            return None
        if not request.isLocal() and not Config.get()["allow_remote_config"]:
            return None
        session_id = request.cookies["owrx-session"].value
        storage = SessionStorage.getSharedInstance()
        session = storage.getSession(session_id)
        if session is None:
            return None
        try:
            user = UserList.getSharedInstance()[session["user"]]
        except KeyError:
            return None
        # changing the password ends all sessions started with the old one
        if session["password"] != user.password.toJson():
            storage.dropSession(session_id)
            return None
        storage.updateSession(session_id, session)
        return user

    def keepSession(self, request, user):
        """Lets the session that changed the password of its user go on."""
        SessionStorage.getSharedInstance().updateSession(
            request.cookies["owrx-session"].value, {"user": user.name, "password": user.password.toJson()}
        )

    @staticmethod
    def isAdmin(user) -> bool:
        return user is not None and user.is_enabled() and not user.must_change_password


class AuthorizationMixin(object):
    def __init__(self, handler, request, options):
        self.authentication = Authentication()
        self.user = self.authentication.getUser(request)
        super().__init__(handler, request, options)

    def isAuthorized(self):
        return Authentication.isAdmin(self.user)

    def handle_request(self):
        if self.isAuthorized():
            super().handle_request()
        else:
            cookie = SimpleCookie()
            cookie["owrx-session"] = ""
            cookie["owrx-session"]["expires"] = "Thu, 01 Jan 1970 00:00:00 GMT"
            self.set_response_cookies(cookie)
            if (
                "x-requested-with" in self.request.headers
                and self.request.headers["x-requested-with"] == "XMLHttpRequest"
            ):
                self.send_response("{}", code=403)
            else:
                target = "{}login?{}".format(self.get_document_root(), parse.urlencode({"ref": self.request.path[1:]}))
                self.send_redirect(target)
