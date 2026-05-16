#!/usr/bin/env bash

function deploy-cloud-run() {
  # FUNCTION PARAMETERS
  local _CLOUDRUN_NAME="$1"
  local _CLOUDRUN_REGION="$2"
  local _DOCKER_SERVICE_NAME="$3"
  local _CLOUDRUN_SERVICE_ACCOUNT="$4"
  local _MIN_INSTANCES="$5"
  local _MAX_INSTANCES="$6"
  local _MEMORY="$7"
  local _CPUS="$8"
  local _VPC_CONNECTOR="$9"

  if [[ ! $_CPUS =~ ^[1-4]$ ]]; then exit 1; fi
  local _CONCURRENCY=$(($_CPUS * 50))

  echo "DEPLOYING $_CLOUDRUN_NAME TO CLOUD RUN IN REGION $_CLOUDRUN_REGION..."
  yes | gcloud run deploy $_CLOUDRUN_NAME \
    --ingress=internal-and-cloud-load-balancing \
    --region $_CLOUDRUN_REGION \
    --image=us-docker.pkg.dev/$DEPLOY_PROJECT_ID/cloudrun/$_DOCKER_SERVICE_NAME \
    --service-account=$_CLOUDRUN_SERVICE_ACCOUNT \
    --platform=managed \
    --min-instances=$_MIN_INSTANCES \
    --max-instances=$_MAX_INSTANCES \
    --concurrency=$_CONCURRENCY \
    --memory=$_MEMORY \
    --cpu=$_CPUS \
    --timeout=300 \
    --allow-unauthenticated \
    --vpc-connector=$_VPC_CONNECTOR \
    --vpc-egress=all-traffic
  echo "DEPLOYED $_CLOUDRUN_NAME TO CLOUD RUN IN REGION $_CLOUDRUN_REGION"
}
