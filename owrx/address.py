import re
from ipaddress import ip_address


def parseHop(text):
    """Address from an entry of X-Forwarded-For, to which some proxies add a port."""
    match = re.fullmatch(r"\[(.+)\](?::\d+)?|([\d.]+):\d+", text.strip())
    return parseIp(text if match is None else match.group(1) or match.group(2))


def parseIp(text):
    """Address from its text, with IPv4 addresses in their own form. None if it is not an address."""
    try:
        return ip_address(re.sub("^::ffff:", "", text.strip(), flags=re.IGNORECASE))
    except ValueError:
        return None


def clientIp(peer: str, forwardedFor: list = None, trustedProxies: list = None):
    """
    Address of whoever made a request, looking through proxies.

    Each proxy adds the address it got the request from to the end of X-Forwarded-For,
    while the client can start the list with anything. So go from the end, and stop at
    the first address that is not a proxy. Without a list of trusted proxies, a
    connection from the local network may come from one proxy. A proxy on this machine
    can always be trusted.

    Takes all X-Forwarded-For headers, as some proxies add their own after that of the
    client. The address is None if a proxy sent something that is not one.
    """
    ip = parseIp(peer)
    if ip is None or not forwardedFor:
        return ip
    trusted = None if trustedProxies is None else {parseIp(p) for p in trustedProxies}
    if trusted is None and not ip.is_private:
        return ip
    for hop in reversed(",".join(forwardedFor).split(",")):
        if trusted is not None and ip not in trusted and not ip.is_loopback:
            break
        ip = parseHop(hop)
        if ip is None or trusted is None:
            break
    return ip
