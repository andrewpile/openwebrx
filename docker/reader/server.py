"""
Reads the text in a picture, for OpenWebRX:

    curl --data-binary @picture.png http://localhost:8080/

Pictures that come in over the radio are noisy, and no single way to clean them
up works for all. So this tries several, and answers with what it read in each:

    {"passes": [[{"text": "de W1AW", "score": 0.97}], ...]}
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import json
import os
import threading
import time

import cv2
import numpy
from rapidocr import RapidOCR

MAX_BYTES = 16 * 1024 * 1024
MAX_PIXELS = 2000 * 2000


def blur(image, sigma: float, scale: int):
    return enlarge(cv2.GaussianBlur(image, (0, 0), sigma), scale)


def enlarge(image, scale: int):
    return cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)


PASSES = [
    lambda image: image,
    lambda image: blur(image, 0.8, 2),
    lambda image: blur(image, 1.3, 2),
    lambda image: blur(image, 1.3, 1),
    lambda image: blur(image, 2, 2),
    lambda image: enlarge(cv2.medianBlur(image, 5), 2),
    lambda image: enlarge(cv2.fastNlMeansDenoisingColored(image, None, 30, 30, 5, 21), 2),
]

threads = int(os.environ.get("THREADS", 1))
cv2.setNumThreads(threads)
engine = RapidOCR(params={
    # Faint text counts too, as whoever asks knows what to look for
    "Det.thresh": 0.2, "Det.box_thresh": 0.3, "Global.text_score": 0.4, "Global.log_level": "error",
    "EngineConfig.onnxruntime.intra_op_num_threads": threads,
})
# One at a time
lock = threading.Lock()


def read(image) -> list:
    passes = []
    for clean in PASSES:
        result = engine(clean(image))
        passes.append([
            {"text": text, "score": round(float(score), 2)}
            for text, score in zip(result.txts or [], result.scores or [])
        ])
    return passes


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.reply(200, {"status": "ok"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= MAX_BYTES:
            self.reply(413, {"error": "picture is missing or too large"})
            return
        image = cv2.imdecode(numpy.frombuffer(self.rfile.read(length), numpy.uint8), cv2.IMREAD_COLOR)
        if image is None or image.shape[0] * image.shape[1] > MAX_PIXELS:
            self.reply(400, {"error": "not a picture, or too large"})
            return
        began = time.time()
        with lock:
            passes = read(image)
        print("Reading a picture took %.1f seconds" % (time.time() - began))
        self.reply(200, {"passes": passes})

    def reply(self, code: int, content: dict):
        data = json.dumps(content).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Ready")
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()
