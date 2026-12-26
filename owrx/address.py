import re
from ipaddress import ip_address


def parseIp(text):
    """Address from its text, with IPv4 addresses in their own form. None if it is not an address."""
    try:
        return ip_address(re.sub("^::ffff:", "", text.strip(), flags=re.IGNORECASE))
    except ValueError:
        return None


def clientIp(peer: str, forwardedFor: str = None, trustedProxies: list = None):
    """
    Address of whoever made a request, looking through proxies.

    Each proxy adds the address it got the request from to the end of X-Forwarded-For,
    while the client can start the list with anything. So go from the end, and stop at
    the first address that is not a proxy. Without a list of trusted proxies, a
    connection from the local network may come from one proxy.
    """
    ip = parseIp(peer)
    if ip is None or not forwardedFor:
        return ip
    trusted = None if trustedProxies is None else {parseIp(p) for p in trustedProxies}
    if trusted is None and not ip.is_private:
        return ip
    for hop in reversed(forwardedFor.split(",")):
        if trusted is not None and ip not in trusted:
            break
        forwarded = parseIp(hop)
        if forwarded is None:
            break
        ip = forwarded
        if trusted is None:
            break
    return ip
