FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    ONMT_INDEX_DIR=/var/lib/onmt/chroma ONMT_DEMO_REQUIRED=1
WORKDIR /srv/onmt
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && mkdir -p /var/lib/onmt/chroma \
    && chown -R 10001:10001 /var/lib/onmt
COPY app/ app/
COPY data/*.qvd data/
COPY data/corpus/ data/corpus/
COPY deployment/start.py deployment/start.py
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "deployment.start"]
