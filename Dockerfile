FROM python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt
COPY --chown=1000:1000 app.py index.html app.js style.css Dockerfile ./
USER 1000:1000
EXPOSE 7860
CMD ["gunicorn","--workers","1","--threads","4","--timeout","45","--bind","0.0.0.0:7860","app:app"]
