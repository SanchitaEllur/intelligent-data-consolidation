FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 ENTITY360_MODE=production ENTITY360_DB=/var/lib/entity360/workspace.sqlite
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 entity360 && mkdir -p /var/lib/entity360 && chown entity360 /var/lib/entity360
COPY *.py ./
COPY .streamlit/config.toml .streamlit/config.toml
USER entity360
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read()"
ENTRYPOINT ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0"]
