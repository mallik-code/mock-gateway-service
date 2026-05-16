#!/usr/bin/env bash

function gcloud-setup() {
  # FUNCTION PARAMETERS
  local _DEPLOY_SERVICE_ACCOUNT="$1"
  local _DEPLOY_PROJECT_ID="$2"

  echo "CONFIGURING gcloud..."

  gcloud config set auth/impersonate_service_account $_DEPLOY_SERVICE_ACCOUNT
  gcloud config set project $_DEPLOY_PROJECT_ID

  echo "CONFIGURED gcloud"
}
