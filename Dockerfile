FROM python:3.14-slim

# No .pyc clutter, and logs appear immediately in `docker logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

# Dependencies first, so this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# The code imports as AllMethods.app..., so the folder keeps its name.
COPY AllMethods ./AllMethods

# Run as a normal user, not root.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')" || exit 1

# Database settings (DB_HOST, DB_USER, ...) are supplied at run time, never baked in.
CMD ["uvicorn", "AllMethods.main:app", "--host", "0.0.0.0", "--port", "8000"]
