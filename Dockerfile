FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && python -c "import nltk; nltk.download('vader_lexicon', download_dir='/usr/share/nltk_data')"
COPY . .
RUN useradd -m appuser && chown -R appuser /app
USER appuser
ENV PORT=5000 NLTK_DATA=/usr/share/nltk_data
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import os,urllib.request as u; u.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/api/v1/health')"
CMD ["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"]
