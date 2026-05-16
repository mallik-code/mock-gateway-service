# Mock Gateway Service - Bitbucket CI/CD Changes Report

> Comparison of **hatch-pay-payment-proxy-service** (reference) vs **hatch-pay-mock-gateway-service** (target)
> to make the mock gateway service deployable to Cloud Run from Bitbucket Pipelines.

---

## 1. Missing File: `bitbucket-pipelines.yml`

**Status**: Does NOT exist in mock gateway service.

This is the primary file needed. Create `bitbucket-pipelines.yml` in the repository root, modeled after the payment proxy service.

### Key Differences from Payment Proxy

The mock gateway is a **simpler service** (no database, no Redis, no private dependencies), so several pipeline steps can be **removed or simplified**:

| Payment Proxy Pipeline Step | Needed in Mock Gateway? | Reason |
|-|-|-|
| `generate-pip-conf` | **NO** | Mock gateway has no private dependencies (`microservice-dependencies`). It only uses public PyPI packages (`fastapi`, `uvicorn`, `pydantic`, `python-multipart`). |
| `run-tox` | **NO** (for now) | Mock gateway has no `tox.ini`, no test suite, and no `tests/` directory. Can be added later when tests are written. |
| `deploy-step-non-prod` | **YES** (simplified) | Required for dev/QA deployments. Must call `build-container` and `deploy-cloud-run`. |
| `deploy-step-prod` | **YES** (UAT only) | Required for UAT dual-region deployment. No production deployment needed. |
| `generate-oas-file` | **NO** (for now) | Mock gateway has no `app/dump_oas.py` file. |
| `sync-oas-file` | **NO** (for now) | No OAS to sync. |

### Recommended Pipeline Structure

> **Note**: This service is NOT deployed to production. Only DEV, QA, and UAT environments.

```
pipelines:
  custom:
    deploy-development:
      - step: Deploy to development (non-prod, single region)
    deploy-qa:
      - step: Deploy to QA (non-prod, single region)
    deploy-uat:
      - step: Deploy to UAT (dual-region)
```

### Pipeline Configuration Details

- **image**: Same as proxy → `us-central1-docker.pkg.dev/hg-wf7xdepfk691plrxxz1u/hg-generic/hg-generic:4`
- **clone**: `depth: full`
- **runners**: Same self-hosted runners (dev for non-prod, prod for UAT)
- **services**: `docker` (required for container build steps)

### Bitbucket Repository Variables to Configure

These must be set per deployment environment in Bitbucket repository settings.

> Values sourced from `docs/mock-gateway-service-config.md`. Items marked **TODO** are missing from that doc and must be filled in.

#### DEV Environment

| Variable | Value | Used In |
|-|-|-|
| `DEPLOY_SERVICE_ACCOUNT` | **TODO** (missing from config doc) | `gcloud-setup.sh` → impersonates this SA to authenticate pipeline to GCP |
| `DEPLOY_PROJECT_ID` | **TODO** (missing from config doc) | `gcloud-setup.sh` → sets GCP project; `build-container.sh` → tags/pushes image to Artifact Registry; `deploy-cloud-run.sh` → pulls image for deploy |
| `APPLICATION_ENV` | **TODO** (base64-encoded `.env`) | `build-container.sh` → decoded into `.env` file baked into Docker image |
| `DOCKER_SERVICE_NAME` | `hg-hatch-pay-mock-gateway-service` | `build-container.sh` → Docker image name; `deploy-cloud-run.sh` → image reference |
| `CLOUDRUN_NAME` | `hg-hatch-pay-mock-gateway-svc-us-central1` | `deploy-cloud-run.sh` → Cloud Run service name |
| `CLOUDRUN_REGION` | `us-central1` | `deploy-cloud-run.sh` → deployment region |
| `CLOUDRUN_SERVICE_ACCOUNT` | `hatch-pay-dev-cr@hg-zcqmtq5ygdrp84mw0zqc.iam.gserviceaccount.com` | `deploy-cloud-run.sh` → runtime identity of the Cloud Run service |
| `MIN_INSTANCES` | **TODO** (missing from config doc) | `deploy-cloud-run.sh` → `--min-instances` autoscaling floor |
| `MAX_INSTANCES` | **TODO** (missing from config doc) | `deploy-cloud-run.sh` → `--max-instances` autoscaling ceiling |
| `MEMORY` | `512Mi` | `deploy-cloud-run.sh` → `--memory` per instance |
| `CPUS` | `1` | `deploy-cloud-run.sh` → `--cpu` per instance (also drives concurrency = CPUs * 50) |
| `VPC_CONNECTOR` | `projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/non-prod-vpc-us-central1` | `deploy-cloud-run.sh` → `--vpc-connector` for network egress |

#### QA Environment

| Variable | Value |
|-|-|
| `DEPLOY_SERVICE_ACCOUNT` | `hg-inv-tf-sa@hg-inv-tf-state-a1fu.iam.gserviceaccount.com` |
| `DEPLOY_PROJECT_ID` | `hg-9smgx0nnq2cb517cuhnu` |
| `APPLICATION_ENV` | **TODO** (base64-encoded `.env`) |
| `DOCKER_SERVICE_NAME` | `hg-hatch-pay-mock-gateway-service` |
| `CLOUDRUN_NAME` | `hg-hatch-pay-mock-gateway-svc-us-central1` |
| `CLOUDRUN_REGION` | `us-central1` |
| `CLOUDRUN_SERVICE_ACCOUNT` | `hatch-pay-qa-cr@hg-9smgx0nnq2cb517cuhnu.iam.gserviceaccount.com` |
| `MIN_INSTANCES` | `0` |
| `MAX_INSTANCES` | `1` |
| `MEMORY` | `512Mi` |
| `CPUS` | `1` |
| `VPC_CONNECTOR` | `projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/non-prod-vpc-us-central1` |

#### UAT Environment (dual-region)

| Variable | Value |
|-|-|
| `DEPLOY_SERVICE_ACCOUNT` | `hg-inv-tf-sa@hg-inv-tf-state-a1fu.iam.gserviceaccount.com` |
| `DEPLOY_PROJECT_ID` | `hg-lvcapq5xg6jbjqr2h816` |
| `APPLICATION_ENV_1` / `APPLICATION_ENV_2` | **TODO** (base64-encoded `.env` per region) |
| `DOCKER_SERVICE_NAME` | `hg-hatch-pay-mock-gateway-service` |
| `CLOUDRUN_NAME_1` | `hg-hatch-pay-mock-gateway-svc-us-central1` |
| `CLOUDRUN_NAME_2` | `hg-hatch-pay-mock-gateway-svc-us-west4` |
| `CLOUDRUN_REGION_1` | `us-central1` |
| `CLOUDRUN_REGION_2` | `us-west4` |
| `CLOUDRUN_SERVICE_ACCOUNT` | `hatch-pay-uat-cr@hg-lvcapq5xg6jbjqr2h816.iam.gserviceaccount.com` |
| `MIN_INSTANCES` | `1` |
| `MAX_INSTANCES` | `1` |
| `MEMORY` | `512Mi` |
| `CPUS` | `1` |
| `VPC_CONNECTOR_1` | `projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/prod-vpc-us-central1` |
| `VPC_CONNECTOR_2` | `projects/hg-zj8cixp0h0y1lntmjqkv/locations/us-central1/connectors/prod-vpc-us-west4` |

#### Global (not per-environment)

| Variable | Value |
|-|-|
| `HG_GCR_JSON_KEY_INFRA_DEV` | GCR auth key for pipeline image (should already exist in Bitbucket workspace) |

**NOT needed** (no private deps, no tests, no OAS): `PIP_CONFIG_FILE`, `TOX_SERVICE_ACCOUNT`, `TOX_PROJECT_ID`, `GCS_OAS_BUCKET_NAME`

---

## 2. File Change: `cicd/scripts/functions/build-container.sh`

**Status**: Exists but differs from payment proxy.

### Current Mock Gateway (4 params)
```
build-container "$APPLICATION_ENV" "$DEPLOY_PROJECT_ID" "$DOCKER_SERVICE_NAME" "$WORKERS"
```

### Payment Proxy (4 params)
```
build-container "$APPLICATION_ENV" "$PIP_CONFIG_FILE" "$DEPLOY_PROJECT_ID" "$DOCKER_SERVICE_NAME"
```

### Differences

| Aspect | Payment Proxy | Mock Gateway | Action Required |
|-|-|-|-|
| Param 2 | `PIP_CONFIG_FILE` (pip.conf for private deps) | `DEPLOY_PROJECT_ID` | **No change needed** - mock gateway correctly omits pip.conf since it has no private dependencies |
| Param 3 | `DEPLOY_PROJECT_ID` | `DOCKER_SERVICE_NAME` | Param order shifted due to pip.conf removal |
| Param 4 | `DOCKER_SERVICE_NAME` | `WORKERS` | Mock gateway adds WORKERS param |
| pip.conf handling | Decodes base64 pip.conf, substitutes password | Not present | Correct - not needed |
| `_WORKERS` env var | Not passed to docker-compose | Passed as `_WORKERS="$_WORKERS"` | Keep as-is if `WORKERS` build arg is desired |

### Decision: WORKERS Parameter

The mock gateway Dockerfile uses `ARG WORKERS` / `ENV WORKERS` and the CMD uses `--workers ${WORKERS}`. The payment proxy does NOT use this pattern (no WORKERS arg).

**Options**:
1. **Keep WORKERS** - Requires adding `WORKERS` as a Bitbucket pipeline variable per environment. Add it to the pipeline step scripts.
2. **Remove WORKERS** - Simplify to match payment proxy pattern. Hardcode workers or remove the flag entirely (FastAPI defaults to 1 worker). This would also simplify the Dockerfile and compose.yaml.

**Recommendation**: Keep WORKERS for flexibility but ensure the pipeline passes it. Add a `WORKERS` Bitbucket variable (e.g., `1` for dev/QA/UAT).

---

## 3. File Change: `cicd/docker/Dockerfile`

**Status**: Exists but differs from payment proxy.

| Aspect | Payment Proxy | Mock Gateway | Action Required |
|-|-|-|-|
| pip.conf | `COPY ./pip.conf /code/pip.conf` + `ENV PIP_CONFIG_FILE=/code/pip.conf` | Not present | **No change needed** - correct for public-only deps |
| WORKERS ARG | Not present | `ARG WORKERS` / `ENV WORKERS=${WORKERS}` | Keep if using WORKERS (see above) |
| CMD format | Exec form: `["fastapi", "run", ...]` | Shell form: `CMD fastapi run ... --workers ${WORKERS}` | **Change recommended**: If keeping WORKERS, shell form is fine (needed for variable expansion). If removing WORKERS, switch to exec form `["fastapi", "run", "app/main.py", "--proxy-headers", "--port", "8080"]` for proper signal handling. |

---

## 4. File Change: `cicd/docker/compose.yaml`

**Status**: Exists but differs from payment proxy.

| Aspect | Payment Proxy | Mock Gateway | Action Required |
|-|-|-|-|
| Build args | None | `args: WORKERS: ${_WORKERS}` | Keep if using WORKERS param |

No other changes needed.

---

## 5. Files That Match (No Changes Needed)

These files are identical or functionally equivalent between both services:

| File | Status |
|-|-|
| `cicd/scripts/functions.sh` | Identical |
| `cicd/scripts/functions/deploy-cloud-run.sh` | Identical |
| `cicd/scripts/functions/gcloud-setup.sh` | Identical |
| `cicd/scripts/functions/gcloud-teardown.sh` | Identical |
| `cicd/scripts/functions/gcs-sync.sh` | Identical |
| `cicd/scripts/functions/generate-oas.sh` | Identical (but not usable - see item 6) |

---

## 6. Files That Can Be Removed (Optional Cleanup)

These files exist in mock gateway but serve no purpose currently:

| File | Reason |
|-|-|
| `cicd/scripts/functions/generate-oas.sh` | Mock gateway has no `app/dump_oas.py`. This script will fail if called. Remove it or create `dump_oas.py`. |
| `cicd/scripts/functions/gcs-sync.sh` | Only used for OAS sync. No use case without OAS generation. |

---

## 7. Missing File: `.env` (for CI/CD)

**Status**: Not in repo (correctly gitignored).

The `build-container.sh` script creates `.env` from the base64-encoded `APPLICATION_ENV` pipeline variable at build time. This is the same pattern as payment proxy.

**Action**: Create the base64-encoded `.env` content for each environment and store as `APPLICATION_ENV` in Bitbucket deployment variables. The mock gateway `.env` is simpler than payment proxy (no database, no Redis, no PubSub config needed).

---

## 8. Missing File: `app/dump_oas.py` (Optional)

**Status**: Does not exist.

If you want OAS generation and GCS sync in the pipeline later, create this file. For now, it's not blocking deployment.

---

## 9. Missing File: `tox.ini` + `tests/` (Optional)

**Status**: Does not exist.

If you want PR-level test gating in the pipeline later, create `tox.ini` and a test suite. For now, not blocking deployment.

---

## Summary: Minimum Changes for Cloud Run Deployment

> Environments: DEV, QA, UAT only. No production deployment.

### Must Do

| # | Change | File | Type |
|-|-|-|-|
| 1 | Create Bitbucket Pipelines configuration (DEV, QA, UAT) | `bitbucket-pipelines.yml` | **New file** |
| 2 | Configure Bitbucket deployment variables (see tables above) | Bitbucket UI | **Configuration** |
| 3 | Fill in DEV-only missing values: `DEPLOY_SERVICE_ACCOUNT`, `DEPLOY_PROJECT_ID`, `MIN_INSTANCES`, `MAX_INSTANCES` (QA and UAT already have these in config doc) | `docs/mock-gateway-service-config.md` + Bitbucket UI | **Configuration** |
| 4 | Prepare base64-encoded `.env` for each environment (`APPLICATION_ENV`) | Bitbucket UI | **Configuration** |

### Should Do

| # | Change | File | Type |
|-|-|-|-|
| 5 | Decide on WORKERS param: keep or remove | `build-container.sh`, `Dockerfile`, `compose.yaml` | **Decision** |
| 6 | Switch CMD to exec form if WORKERS removed | `cicd/docker/Dockerfile` | **Edit** |

### Nice to Have (Later)

| # | Change | File | Type |
|-|-|-|-|
| 7 | Remove unused `generate-oas.sh` | `cicd/scripts/functions/generate-oas.sh` | **Delete** |
| 8 | Remove unused `gcs-sync.sh` | `cicd/scripts/functions/gcs-sync.sh` | **Delete** |
| 9 | Add `dump_oas.py` for OAS generation | `app/dump_oas.py` | **New file** |
| 10 | Add tests and `tox.ini` for PR gating | `tox.ini`, `tests/` | **New files** |
| 11 | Add PR pipeline trigger with test step | `bitbucket-pipelines.yml` | **Edit** |
