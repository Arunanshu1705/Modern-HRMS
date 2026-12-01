# API image built from the project root: docker build -t peoplehub-backend .
# (docker compose uses backend/Dockerfile and frontend/Dockerfile.)
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
RUN useradd --create-home peoplehub && mkdir -p payslips && chown -R peoplehub payslips     && chmod +x docker-entrypoint.sh
USER peoplehub
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
