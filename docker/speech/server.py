"""
Turns speech into text, for OpenWebRX. It answers the same requests as the
servers of OpenAI and whisper.cpp do:

    curl -F file=@recording.mp3 http://localhost:8080/v1/audio/transcriptions

The model is NVIDIA's Parakeet TDT 0.6B v2. It only knows English, but unlike
Whisper it does not make up text when all it gets is noise.
"""

from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO

import json
import os
import threading
import time

import numpy
import onnx_asr
import onnxruntime
import soundfile

RATE = 16000
# Seconds of sound to look at in one go, more takes more memory
PART = 25
# Seconds at the end of each part in which to look for a pause to cut at
CUT = 6
# Seconds without a word that begin a new line
PAUSE = 1.2
# Seconds that a line should have at least, short sentences share one
LINE = 5
MAX_BYTES = 64 * 1024 * 1024
MAX_SECONDS = 60 * 60
# Sound with more samples per second may only be shorter
MAX_RATE = 48000
# Requests to take at a time, the others are asked to come back later
MAX_REQUESTS = 4

options = onnxruntime.SessionOptions()
options.intra_op_num_threads = int(os.environ.get("THREADS", 1))
# Do not hold on to the memory between requests
options.enable_cpu_mem_arena = False
model = onnx_asr.load_model(
    "nemo-parakeet-tdt-0.6b-v2", quantization="int8", sess_options=options, providers=["CPUExecutionProvider"]
).with_timestamps()
# One at a time
lock = threading.Lock()
places = threading.BoundedSemaphore(MAX_REQUESTS)


class TooLong(ValueError):
    pass


def read(data: bytes) -> numpy.ndarray:
    with soundfile.SoundFile(BytesIO(data)) as file:
        rate = file.samplerate
        # A small file can hold a lot of sound, do not unpack more than allowed
        limit = MAX_SECONDS * min(rate, MAX_RATE)
        blocks, length = [], 0
        while len(block := file.read(65536, dtype="float32", always_2d=True)) > 0:
            length += len(block)
            if length > limit:
                raise TooLong("sound is longer than {0} seconds".format(MAX_SECONDS))
            blocks.append(block.mean(axis=1))
    sound = numpy.concatenate(blocks) if blocks else numpy.zeros(0, "float32")
    if rate != RATE:
        times = numpy.arange(int(len(sound) * RATE / rate)) * rate / RATE
        sound = numpy.interp(times, numpy.arange(len(sound)), sound).astype("float32")
    return sound


def split(sound):
    """Parts of the sound with the position of each, cut where it is quiet."""
    start = 0
    while start < len(sound):
        end = min(len(sound), start + PART * RATE)
        if end < len(sound):
            block = RATE // 10
            tail = numpy.abs(sound[end - CUT * RATE:end]).reshape(-1, block).mean(axis=1)
            end += -CUT * RATE + int(tail.argmin()) * block + block // 2
        # There is nothing to recognize in the last few milliseconds
        if end - start > RATE // 5:
            yield start / RATE, sound[start:end]
        start = end


def transcribe(sound) -> list:
    segments = []
    for offset, part in split(sound):
        result = model.recognize(part, sample_rate=RATE)
        text, start, last = "", 0, 0
        for token, t in zip(result.tokens, result.timestamps):
            done = (text.rstrip().endswith((".", "?", "!")) and t - start >= LINE) or t - last > PAUSE
            # Tokens that continue a word have no space in front
            if text and done and token.startswith(" "):
                segments.append((offset + start, offset + last, text))
                text = ""
            if not text:
                start = t
            text += token
            last = t
        if text:
            segments.append((offset + start, offset + last, text))
    return [
        {"id": i, "start": round(float(start), 1), "end": round(float(end), 1), "text": text.strip()}
        for i, (start, end, text) in enumerate(segments)
    ]


class Handler(BaseHTTPRequestHandler):
    # Seconds to wait for a client that has gone silent
    timeout = 60

    def do_GET(self):
        self.reply(200, {"status": "ok"})

    def do_POST(self):
        if not places.acquire(blocking=False):
            # Clients only read the answer once they have sent everything
            self.discard()
            self.reply(503, {"error": "busy, try again later"})
            return
        try:
            self.transcribe()
        finally:
            places.release()

    def discard(self):
        length = self.headers.get("Content-Length", "")
        left = min(int(length), MAX_BYTES) if length.isdecimal() else 0
        while left > 0 and (data := self.rfile.read(min(left, 65536))):
            left -= len(data)

    def transcribe(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self.reply(400, {"error": "bad Content-Length"})
            return
        if not 0 < length <= MAX_BYTES:
            self.reply(413, {"error": "file is missing or too large"})
            return
        body = self.rfile.read(length)
        head = "Content-Type: {0}\r\n\r\n".format(self.headers.get("Content-Type", "")).encode()
        form = BytesParser(policy=HTTP).parsebytes(head + body)
        file = next((p for p in form.iter_parts() if p.get_param("name", header="content-disposition") == "file"), None)
        if file is None:
            self.reply(400, {"error": "no file in the request"})
            return
        try:
            sound = read(file.get_payload(decode=True))
        except TooLong as e:
            self.reply(413, {"error": str(e)})
            return
        except soundfile.LibsndfileError as e:
            self.reply(400, {"error": str(e)})
            return
        began = time.time()
        with lock:
            segments = transcribe(sound)
        seconds = len(sound) / RATE
        print("%.0f seconds of sound took %.0f seconds" % (seconds, time.time() - began))
        self.reply(200, {
            "text": " ".join(s["text"] for s in segments),
            "duration": round(seconds, 1),
            "segments": segments,
        })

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
