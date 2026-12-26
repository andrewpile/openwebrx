import urllib.request
import uuid


def postSound(url: str, fileName: str, contentType: str, sound: bytes, fields: dict, timeout: float) -> bytes:
    """
    Sends a sound file to a speech to text server, and returns the answer
    """
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
        for k, v in fields.items()
    ]
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fileName}"\r\nContent-Type: {contentType}\r\n\r\n'
    )
    body = "".join(parts).encode() + sound + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()
