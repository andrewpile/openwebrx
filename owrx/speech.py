import urllib.request
import uuid


def postSound(url: str, fileName: str, contentType: str, sound: bytes, fields: dict, timeout: float) -> bytes:
    """
    Sends a sound file to a speech to text server, and returns the answer
    """
    boundary = uuid.uuid4().hex
    parts = [
        '--{0}\r\nContent-Disposition: form-data; name="{1}"\r\n\r\n{2}\r\n'.format(boundary, k, v)
        for k, v in fields.items()
    ]
    parts.append(
        '--{0}\r\nContent-Disposition: form-data; name="file"; filename="{1}"\r\nContent-Type: {2}\r\n\r\n'.format(
            boundary, fileName, contentType
        )
    )
    body = "".join(parts).encode() + sound + "\r\n--{0}--\r\n".format(boundary).encode()
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()
