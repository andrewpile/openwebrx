# Reads the text in received pictures, see server.py
FROM python:3.12-slim

# The usual opencv needs a graphics library, which nothing here uses
RUN pip install --no-cache-dir --root-user-action=ignore "rapidocr==3.10.1" "onnxruntime==1.32.0" \
    && pip uninstall -y --root-user-action=ignore opencv-python \
    && pip install --no-cache-dir --root-user-action=ignore "opencv-python-headless==5.1.0.95"
# Gets the models
RUN python -c "from rapidocr import RapidOCR; RapidOCR()"

COPY server.py /
USER nobody
EXPOSE 8080
CMD ["python", "-u", "/server.py"]
