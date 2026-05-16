# CLAUDE.md - Hatch Pay Mock Gateway Service

## Project Overview

A FastAPI mock service simulating the Tempus Technologies payment gateway. Used for testing edge cases (timeouts, retries, declines) without hitting the live gateway.

## Technology Stack

- **Framework**: FastAPI
- **Language**: Python 3.13
- **Containerization**: Docker (multi-stage build)
- **Deployment**: Google Cloud Run via Bitbucket Pipelines
- **Dependencies**: `fastapi`, `uvicorn`, `pydantic`, `python-multipart` (public PyPI only, no private packages)

## Project Structure

```
app/
  main.py                  # FastAPI entry point (port 8083 locally, 8080 in Cloud Run)
  api/v1/router.py         # All endpoints: payment ops, tokenization, iframe
  core/enums.py            # OperationName and MockScenario enums
  services/scenario_service.py  # Scenario-based response logic
cicd/
  docker/
    Dockerfile             # Multi-stage build, non-root user, WORKERS arg
    compose.yaml           # Docker compose for CI/CD builds
  scripts/
    functions.sh           # Sources all function scripts
    functions/
      build-container.sh   # Builds + pushes Docker image to Artifact Registry
      deploy-cloud-run.sh  # Deploys to Cloud Run
      gcloud-setup.sh      # GCP auth via service account impersonation
      gcloud-teardown.sh   # GCP auth cleanup
      generate-oas.sh      # (unused) OAS generation - no dump_oas.py exists
      gcs-sync.sh          # (unused) GCS sync - no OAS to sync
bitbucket-pipelines.yml    # CI/CD pipeline config (DEV, QA, UAT only)
```

## CI/CD & Deployment

- **Environments**: DEV (single region), QA (single region), UAT (dual-region: us-central1 + us-west4)
- **No production deployment** - this is a mock/test service
- **Pipeline**: Bitbucket custom pipelines triggered manually
- **Container registry**: `us-docker.pkg.dev/{PROJECT_ID}/cloudrun/`
- **Runners**: Self-hosted (dev for non-prod, prod for UAT)
- **No private dependencies** - unlike payment-proxy-service, no `pip.conf` or `generate-pip-conf` step needed
- **No tests** - no `tox.ini` or `tests/` directory exists yet
- **No OAS generation** - no `dump_oas.py` exists; `generate-oas.sh` and `gcs-sync.sh` are unused

## Key Architectural Decisions

- `build-container.sh` takes 4 params: `APPLICATION_ENV`, `DEPLOY_PROJECT_ID`, `DOCKER_SERVICE_NAME`, `WORKERS` (differs from payment-proxy which has `PIP_CONFIG_FILE` instead of `WORKERS`)
- Dockerfile uses shell form CMD (not exec form) to support `${WORKERS}` variable expansion
- `deploy-cloud-run.sh` calculates concurrency as `CPUS * 50`
- `.env` is not in repo; created at build time from base64-encoded `APPLICATION_ENV` Bitbucket variable

## Running Locally

```bash
pip install -r requirements.txt
python -m app.main          # Starts on port 8083
```

## Mock Scenarios

Scenarios (TIMEOUT, DECLINED, etc.) are triggered via amount values (e.g., CCAMT=1.00 for TIMEOUT).
