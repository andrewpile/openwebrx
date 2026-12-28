from datetime import timedelta
from http.cookies import SimpleCookie
from unittest import TestCase
from unittest.mock import patch

from owrx.controllers.admin import Authentication
from owrx.controllers.session import LoginThrottle, SessionStorage, localTarget
from owrx.users import CleartextPassword, User, UserList


class LocalTargetTest(TestCase):
    def testPagesOfThisReceiver(self):
        self.assertEqual(localTarget("settings/sdr/a%20b"), "/settings/sdr/a%20b")
        self.assertEqual(localTarget("/clients"), "/clients")

    def testAnythingElse(self):
        self.assertEqual(localTarget(None), "/settings")
        self.assertEqual(localTarget("//example.com"), "/example.com")
        for ref in ["/", "/\\example.com", "/\t/example.com", "/x\r\nSet-Cookie: a=b", "/\u00e9"]:
            self.assertEqual(localTarget(ref), "/settings")


class LoginThrottleTest(TestCase):
    def testBlocksOnlyTheAddressThatFailed(self):
        throttle = LoginThrottle()
        for _ in range(LoginThrottle.maxFailures):
            self.assertTrue(throttle.allowAttempt("a"))
        self.assertFalse(throttle.allowAttempt("a"))
        self.assertTrue(throttle.allowAttempt("b"))
        throttle.clear("a")
        self.assertTrue(throttle.allowAttempt("a"))

    def testOldFailuresDoNotCount(self):
        throttle = LoginThrottle()
        throttle.period = timedelta(0)
        for _ in range(LoginThrottle.maxFailures + 1):
            self.assertTrue(throttle.allowAttempt("a"))


class Request:
    def __init__(self, key, local=True):
        self.cookies = SimpleCookie({"owrx-session": key})
        self.local = local

    def isLocal(self):
        return self.local


class AuthenticationTest(TestCase):
    def setUp(self):
        self.user = User("admin", True, CleartextPassword("one"))
        users = UserList()
        users.refresh = lambda: None
        users.users = {"admin": self.user}
        self.users = users
        for target, value in [
            ("owrx.controllers.admin.UserList.getSharedInstance", users),
            ("owrx.controllers.admin.Config.get", {"allow_remote_config": False}),
        ]:
            patcher = patch(target, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.key = SessionStorage.getSharedInstance().startSession(
            {"user": "admin", "password": self.user.password.toJson()}
        )

    def testSession(self):
        self.assertIs(Authentication().getUser(Request(self.key)), self.user)
        self.assertIsNone(Authentication().getUser(Request("other")))

    def testRemoteAccessTurnedOff(self):
        self.assertIsNone(Authentication().getUser(Request(self.key, local=False)))

    def testNewPasswordEndsSessions(self):
        self.user.setPassword(CleartextPassword("two"))
        self.assertIsNone(Authentication().getUser(Request(self.key)))

    def testSessionThatChangedThePasswordGoesOn(self):
        self.user.setPassword(CleartextPassword("two"))
        Authentication().keepSession(Request(self.key), self.user)
        self.assertIs(Authentication().getUser(Request(self.key)), self.user)

    def testAuthenticate(self):
        self.assertIs(self.users.authenticate("admin", "one"), self.user)
        self.assertIsNone(self.users.authenticate("admin", "two"))
        self.assertIsNone(self.users.authenticate("nobody", ""))
        self.user.disable()
        self.assertIsNone(self.users.authenticate("admin", "one"))
