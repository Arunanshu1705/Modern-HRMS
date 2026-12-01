# API image built from the project root: docker build -t peoplehub-backend .
# (docker compose uses backend/Dockerfile and frontend/Dockerfile.)
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements-search.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-search.txt
RUN useradd --create-home peoplehub && mkdir -p payslips chroma_data && chown -R peoplehub payslips chroma_data
USER peoplehub
# Embedding model for CV search (79 MB). Before the code, so code changes do not download it again,
# and in the image, so searching needs no internet access.
RUN python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; E()(['x'])" > /dev/null 2>&1     && rm -f ~/.cache/chroma/onnx_models/*/onnx.tar.gz
USER root
COPY backend/ .
RUN chmod +x docker-entrypoint.sh
USER peoplehub
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
