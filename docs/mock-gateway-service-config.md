# Mock Gateway Service

## DEV Environment

``` env
DOCKER_SERVICE_NAME=hg-hatch-pay-mock-gateway-service

CLOUDRUN_NAME=hg-hatch-pay-mock-gateway-svc-us-central1
CLOUDRUN_REGION=us-central1
CLOUDRUN_SERVICE_ACCOUNT=hatch-pay-dev-cr@hg-zcqmtq5ygdrp84mw0zqc.iam.gserviceaccount.com

MEMORY=512Mi
CPUS=1

VPC_CONNECTOR=projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/non-prod-vpc-us-central1

GCS_OAS_BUCKET_NAME=hg-hatch-pay-dev-openapi-specifications
```

------------------------------------------------------------------------

## QA Environment

``` env
DEPLOY_SERVICE_ACCOUNT=hg-inv-tf-sa@hg-inv-tf-state-a1fu.iam.gserviceaccount.com
DEPLOY_PROJECT_ID=hg-9smgx0nnq2cb517cuhnu

DOCKER_SERVICE_NAME=hg-hatch-pay-mock-gateway-service

CLOUDRUN_NAME=hg-hatch-pay-mock-gateway-svc-us-central1
CLOUDRUN_REGION=us-central1
CLOUDRUN_SERVICE_ACCOUNT=hatch-pay-qa-cr@hg-9smgx0nnq2cb517cuhnu.iam.gserviceaccount.com

MIN_INSTANCES=0
MAX_INSTANCES=1

MEMORY=512Mi
CPUS=1

VPC_CONNECTOR=projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/non-prod-vpc-us-central1

GCS_OAS_BUCKET_NAME=hg-hatch-pay-qa-openapi-specifications
```

------------------------------------------------------------------------

## UAT Environment

``` env
DEPLOY_SERVICE_ACCOUNT=hg-inv-tf-sa@hg-inv-tf-state-a1fu.iam.gserviceaccount.com
DEPLOY_PROJECT_ID=hg-lvcapq5xg6jbjqr2h816

DOCKER_SERVICE_NAME=hg-hatch-pay-mock-gateway-service

CLOUDRUN_NAME_1=hg-hatch-pay-mock-gateway-svc-us-central1
CLOUDRUN_NAME_2=hg-hatch-pay-mock-gateway-svc-us-west4

CLOUDRUN_REGION_1=us-central1
CLOUDRUN_REGION_2=us-west4

CLOUDRUN_SERVICE_ACCOUNT=hatch-pay-uat-cr@hg-lvcapq5xg6jbjqr2h816.iam.gserviceaccount.com

MIN_INSTANCES=1
MAX_INSTANCES=1

MEMORY=512Mi
CPUS=1

VPC_CONNECTOR_1=projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/prod-vpc-us-central1
VPC_CONNECTOR_2=projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/prod-vpc-us-west4

GCS_OAS_BUCKET_NAME=hg-hatch-pay-uat-openapi-specifications
```
