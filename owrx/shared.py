import threading


class Shared(object):
    """
    Base of all classes that the whole receiver has only one instance of.
    Each class creates its own on first use, no matter how many threads ask for it at the same time.
    """

    sharedInstance = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.sharedInstance = None
        # creating one instance may need another one, or even look at itself
        cls.creationLock = threading.RLock()

    @classmethod
    def createShared(cls):
        return cls()

    @classmethod
    def getSharedInstance(cls):
        if cls.sharedInstance is None:
            with cls.creationLock:
                if cls.sharedInstance is None:
                    cls.sharedInstance = cls.createShared()
        return cls.sharedInstance
