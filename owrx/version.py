import re

openwebrx_version = "v1.2.134"


def parseVersion(text: str) -> tuple:
    """Numbers of a version, to compare it with others. Ignores what comes before and after, as in "v2.7.0-rc1"."""
    match = re.search(r"\d+(\.\d+)*", text)
    return tuple(int(n) for n in match.group(0).split(".")) if match else ()
