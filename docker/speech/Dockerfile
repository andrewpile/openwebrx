# Speech to text for recorded conversations, see server.py
FROM python:3.12-slim

RUN pip install --no-cache-dir --root-user-action=ignore "onnx-asr[cpu,hub]==0.13.0" "soundfile==0.14.0"
ENV HF_HOME=/models
RUN python -c "import onnx_asr; onnx_asr.load_model('nemo-parakeet-tdt-0.6b-v2', quantization='int8')" && chmod -R a+rX /models
ENV HF_HUB_OFFLINE=1

COPY server.py /
USER nobody
EXPOSE 8080
CMD ["python", "-u", "/server.py"]
