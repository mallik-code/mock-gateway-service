#!/usr/bin/env bash

function gcloud-teardown() {
    gcloud config unset auth/impersonate_service_account
    gcloud config unset project

    echo "TEARDOWN gcloud"
}