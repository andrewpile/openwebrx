import importlib.util
import sys
import types


class StubModule(types.ModuleType):
    """Stands in for a native library, with an empty class for whatever gets imported from it."""

    __path__ = []

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = type(name, (), {})
        setattr(self, name, value)
        return value


# Tests of anything that does not process signals work without the library
if importlib.util.find_spec("pycsdr") is None:
    for name in ["pycsdr", "pycsdr.modules", "pycsdr.types"]:
        sys.modules[name] = StubModule(name)
