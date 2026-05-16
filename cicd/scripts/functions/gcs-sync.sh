#!/usr/bin/env bash

function gcs-sync() {
  # FUNCTION PARAMETERS
  local _OUTPUT_DIR="$1"
  local _GCS_BUCKET_NAME="$2"
  local _GCS_BUCKET_PREFIX="$3"

  echo "SYNCING TERRAFORM FILES TO GCS BUCKET..."
  pushd ${_OUTPUT_DIR} || exit 1

  gcloud storage rsync . gs://$_GCS_BUCKET_NAME/$_GCS_BUCKET_PREFIX --recursive

  popd
  echo "SYNCED TERRAFORM FILES TO GCS BUCKET"
}
