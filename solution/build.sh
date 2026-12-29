#!/usr/bin/env bash
set -euo pipefail

: "${APP_ECR_REPO:?APP_ECR_REPO is required}"
: "${APP_CLUSTER:?APP_CLUSTER is required}"
: "${APP_SERVICE:?APP_SERVICE is required}"
: "${AWS_DEFAULT_REGION:?AWS_DEFAULT_REGION is required}"

IMAGE_TAG="${COMMIT_ID:-local}"

# Processed data that is not in git (weekly snapshots, gaps) comes from the project
# bucket and is baked into the image. If the build role cannot read the bucket, the
# build continues with whatever is in the repo, so a deploy never breaks on this step.
DATA_BUCKET="${DATA_BUCKET:-sharkydefense-data-891377155936-eu-west-3}"
echo "Syncing processed data from s3://${DATA_BUCKET}/processed/"
if aws s3 sync "s3://${DATA_BUCKET}/processed/" data/processed/ --only-show-errors --region "$AWS_DEFAULT_REGION"; then
  echo "Data sync done."
else
  echo "WARNING: data sync from S3 failed; building with the data files in the repo only."
fi
ls -lR data/processed || true

echo "Building participant image ${APP_ECR_REPO}:${IMAGE_TAG}"
aws ecr get-login-password --region "$AWS_DEFAULT_REGION" |
  docker login --username AWS --password-stdin "${APP_ECR_REPO%%/*}"
docker build -t "${APP_ECR_REPO}:${IMAGE_TAG}" .
docker push "${APP_ECR_REPO}:${IMAGE_TAG}"
docker tag "${APP_ECR_REPO}:${IMAGE_TAG}" "${APP_ECR_REPO}:latest"
docker push "${APP_ECR_REPO}:latest"

aws ecs update-service \
  --cluster "$APP_CLUSTER" \
  --service "$APP_SERVICE" \
  --desired-count 1 \
  --force-new-deployment \
  --region "$AWS_DEFAULT_REGION" >/dev/null

echo "Participant service deployment requested."
