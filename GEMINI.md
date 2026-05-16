# GEMINI.md - Hatch Pay Mock Gateway Service

## Project Overview

The **Hatch Pay Mock Gateway Service** is a dedicated utility used to simulate the Behavior of the Tempus Technologies payment gateway. It is designed to facilitate testing of edge cases, error handling, and complex transaction flows (like timeout-reversal-retry) that are difficult to reproduce with a live sandbox.

## Technology Stack

- **Framework**: FastAPI
- **Language**: Python 3.13
- **Containerization**: Docker (multi-stage build)
- **Deployment**: Google Cloud Run via Bitbucket Pipelines
- **Dependencies**: `fastapi`, `uvicorn`, `pydantic`, `python-multipart` (public PyPI only)

## Supported Operations

The service maps internal operation names to the corresponding Tempus endpoint paths:

- `CCAUTH` -> `/CCAUTH` (Authorize, Auth & Capture)
- `CCFORCEAUTH` -> `/CCFORCEAUTH` (Capture)
- `CCREVERSE` -> `/CCREVERSE` (Reversal/Void)
- `CCCREDIT` -> `/CCCREDIT` (Refund)
- `CCRECEIPTRETRIEVE` -> `/CCRECEIPTRETRIEVE` (Inquiry)

## Scenario Simulation

Behaviors are triggered using specific fields in the request body (e.g., `CCAMT` or `RNID`).

| Header Value                | Description                             | Tempus Code |
| :-------------------------- | :-------------------------------------- | :---------- |
| `TIMEOUT`                   | Simulate persistent network timeout     | (N/A)       |
| `RETRYABLE_ERROR`           | Connection error / Retry allowed        | `-153`      |
| `GATEWAY_TIMEOUT_RECONCILE` | Gateway timeout / Manual reconciliation | `-155`      |
| `AUTO_REVERSED`             | Permanent failure / Auto-reversed       | `-159`      |
| `DECLINED`                  | Transaction declined by processor       | `100`       |

## iFrame Simulation Flow

1. **Session Creation**: `POST /v1/iframe-session`
   - Accepts a JSON payload with `TRANSACTION` object containing `RNID`, `RNCERT`, `REFERURL`, etc.
   - Returns a JSON with `TRANRESP` containing `SESSIONID` and optionally `IFRAME_URL`.
   - **Important**: The backend `SessionIDHandler` specifically looks for `SESSIONID` in the response.
2. **iFrame Render**: `GET /v1/iframe`
   - Renders a mock payment form.
   - Accepts `session_id` and `refer_url` as query parameters.
   - Clicking "Complete Payment" performs a `POST` to the `refer_url` with mock session data.
   - Includes a "Cancel" link for testing abandonment.

## CI/CD Deployment

- **Pipeline**: Bitbucket Pipelines with custom triggers (`deploy-development`, `deploy-qa`, `deploy-uat`)
- **Environments**: DEV (single region), QA (single region), UAT (dual-region: `us-central1` + `us-west4`)
- **No production deployment** — this is a mock/test service
- **Container registry**: GCP Artifact Registry (`us-docker.pkg.dev`)
- **Runners**: Self-hosted (dev for non-prod, prod for UAT)
- **No private dependencies** — unlike payment-proxy-service, no `pip.conf` needed
- **No tests or OAS generation** in pipeline yet

### Pipeline Flow

1. `gcloud-setup` — Authenticates via service account impersonation
2. `build-container` — Decodes base64 `.env`, builds Docker image, pushes to Artifact Registry
3. `deploy-cloud-run` — Deploys to Cloud Run with resource config and VPC connector
4. `gcloud-teardown` — Cleans up auth config

## Local Usage

- **Python**: `python -m app.main` (Port 8083)
- **Docker**: `docker build -t mock-gateway . && docker run -p 8083:8083 mock-gateway`
- **Integration**: Update `GATEWAY_URL` in the Payment Proxy Service to point to this mock service.
