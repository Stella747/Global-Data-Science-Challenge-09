# WWF reference solution (backend/ FastAPI API + frontend/ static demo),
# served as a single container so no CORS/base-URL wiring is needed once
# deployed. Build context MUST be the repo root (this Dockerfile reaches up
# into backend/, frontend/, data/processed via paths relative to root):
#
#   docker build -t sharkydefense .
#
FROM python:3.12-slim
WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY frontend ./frontend

# Processed data the API reads at run time. The backend opens it with paths relative
# to the working directory (data/processed/...), so it lives under /srv and the app
# runs from /srv. It must NOT go to /app/data/processed: the ECS task definition mounts
# a read-only EFS volume there, which would hide these files. build.sh fills
# data/processed from the project S3 bucket (snapshots and gaps are not in git).
COPY data/processed /srv/data/processed

ENV PYTHONPATH=/app
WORKDIR /srv
EXPOSE 8080
CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8080"]
