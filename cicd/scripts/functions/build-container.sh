#!/usr/bin/env bash

function build-container() {
  # FUNCTION PARAMETERS
  local _APPLICATION_ENV="$1"
  local _DEPLOY_PROJECT_ID="$2"
  local _DOCKER_SERVICE_NAME="$3"
  local _WORKERS="$4"

  echo "CREATING .env FILE..."
  echo ${_APPLICATION_ENV} | base64 -d > .env
  echo "CREATED .env FILE"

  echo "BUILDING DOCKER IMAGE..."
  export DOCKER_BUILDKIT=0
  _DOCKER_IMAGE_NAME="$_DOCKER_SERVICE_NAME" _WORKERS="$_WORKERS" docker-compose -f ./cicd/docker/compose.yaml build --no-cache
  echo "BUILT DOCKER IMAGE"

  echo "PUSHING DOCKER IMAGE TO GCP..."
  gcloud auth configure-docker us-docker.pkg.dev --quiet
  local _DOCKER_ACCESS_TOKEN=$(gcloud auth print-access-token)
  echo $_DOCKER_ACCESS_TOKEN | docker login -u oauth2accesstoken --password-stdin https://us-docker.pkg.dev
  docker tag $_DOCKER_SERVICE_NAME us-docker.pkg.dev/$_DEPLOY_PROJECT_ID/cloudrun/$_DOCKER_SERVICE_NAME
  docker push us-docker.pkg.dev/$_DEPLOY_PROJECT_ID/cloudrun/$_DOCKER_SERVICE_NAME
  docker logout https://us-docker.pkg.dev
  rm -f /root/.docker/config.json # Clean up Docker config to avoid conflicts
  echo "PUSHED DOCKER IMAGE TO GCP"
}
