# Hatch Pay Mock Gateway Service

A FastAPI (Python 3.13) mock service that simulates the **Tempus Technologies** payment gateway for local development and testing. It allows developers to test timeout handling, error scenarios, declines, and success flows without connecting to the real Tempus gateway.

> **Important:** All Tempus responses return HTTP 200 — even for errors. `TRANSUCCESS=TRUE/FALSE` inside the JSON body differentiates success from failure. This mock follows the same convention.

## Architecture

```
app/
├── main.py                  # FastAPI app entry point
├── api/v1/router.py         # All endpoints + Pydantic models + openapi_examples (Swagger dropdown)
├── core/enums.py            # OperationName and MockScenario enums
├── core/mock_config.py      # Runtime-configurable settings (timeout sleep, etc.)
└── services/scenario_service.py  # Response builder (success, timeout, errors per scenario)
```

## Service URLs

### Local Docker / Docker Compose

| Surface | URL |
| :------ | :-- |
| Backend base URL | `http://localhost:8083` |
| Transaction dashboard UI | `http://localhost:8083/ui/dashboard` |
| Swagger UI | `http://localhost:8083/docs` |
| OpenAPI JSON | `http://localhost:8083/openapi.json` |
| Transactions API | `http://localhost:8083/ui/api/transactions` |
| Transactions download | `http://localhost:8083/ui/api/transactions/download?fmt=csv` |

### Cloud Run

The service is deployed to DEV, QA, and UAT only. Use the Cloud Run service URL for the deployed backend and append the same paths:

| Environment | Cloud Run service | Backend URL | Dashboard UI |
| :---------- | :---------------- | :---------- | :----------- |
| DEV | `hg-hatch-pay-mock-gateway-svc-us-central1` | `<DEV_CLOUD_RUN_URL>` | `<DEV_CLOUD_RUN_URL>/ui/dashboard` |
| QA | `hg-hatch-pay-mock-gateway-svc-us-central1` | `<QA_CLOUD_RUN_URL>` | `<QA_CLOUD_RUN_URL>/ui/dashboard` |
| UAT us-central1 | `hg-hatch-pay-mock-gateway-svc-us-central1` | `<UAT_US_CENTRAL1_CLOUD_RUN_URL>` | `<UAT_US_CENTRAL1_CLOUD_RUN_URL>/ui/dashboard` |
| UAT us-west4 | `hg-hatch-pay-mock-gateway-svc-us-west4` | `<UAT_US_WEST4_CLOUD_RUN_URL>` | `<UAT_US_WEST4_CLOUD_RUN_URL>/ui/dashboard` |

## Endpoints

| Method | Endpoint                          | Description                                           |
| :----- | :-------------------------------- | :---------------------------------------------------- |
| `GET`  | `/`                               | Health check / service info                           |
| `POST` | `/v1/mock-gateway/{operation}`    | Payment operations (see supported operations below)   |
| `POST` | `/v1/tokenization`                | Returns a mock credit card token                      |
| `POST` | `/v1/mock-gateway/iframe-session` | Creates a mock Tempus iFrame session (returns URL)    |
| `GET`  | `/v1/mock-gateway/iframe`         | Renders the mock payment iFrame HTML page             |
| `GET`  | `/v1/admin/config`                | View current runtime config (timeout sleep, etc.)     |
| `PUT`  | `/v1/admin/config`                | Update runtime config without restarting the service  |
| `GET`  | `/ui/dashboard`                   | Transaction dashboard UI                              |
| `GET`  | `/ui/api/transactions`            | Paginated transaction list for the dashboard          |
| `GET`  | `/ui/api/transactions/download`   | Download transaction history as CSV or JSON           |

### Supported Operations (via `{operation}` path param)

| Operation          | Description                  | Trigger Field    |
| :----------------- | :--------------------------- | :--------------- |
| `CCAUTH`           | Credit card sale/auth        | `CCAMT`          |
| `CCCREDIT`         | Refund                       | `CCAMT`          |
| `CCREVERSE`        | Void/reversal                | `CCREVERSEAMT`   |
| `PPREQUESTPAYMENT` | iFrame session request       | `RNID`           |
| `CCRECEIPTRETRIEVE`| Receipt lookup               | N/A (always success) |

## Scenario Triggering

Scenarios are triggered by **amount values** (for card operations) or **RNID values** (for PPREQUESTPAYMENT). No special headers needed.

> **Happy Path Convention:** Use **`25.00`** as the standard amount for all successful transactions. Use **`123456`** as the RNID for PPREQUESTPAYMENT success. Any value outside the reserved ranges below will return success.

### CCAUTH Scenarios (triggered by `CCAMT`)

| CCAMT       | Scenario              | TRANSUCCESS | TRANRESPERRCODE | Description                                       |
| :---------- | :-------------------- | :---------- | :-------------- | :------------------------------------------------ |
| **`25.00`** | **HAPPY PATH**        | `TRUE`      | `0`             | **Use this for normal successful auth/capture**   |
| `1.00`      | TIMEOUT               | `FALSE`     | `-155`          | Bank/processor timeout. Sleeps `timeout_sleep_seconds` (default 2s) then returns error. |
| `2.00`      | RETRYABLE_ERROR       | `FALSE`     | `-153`          | Unable to connect to processor                    |
| `3.00`      | GATEWAY_TIMEOUT       | `FALSE`     | `-155`          | Timed out waiting for response from bank          |
| `4.00`      | AUTO_REVERSED         | `FALSE`     | `-159`          | Tempus auto-reversed the transaction              |
| `5.00`      | DECLINED              | `FALSE`     | `100`           | Card declined by issuing bank                     |
| Other       | SUCCESS               | `TRUE`      | `0`             | Any amount not in 1.00–5.00 returns approved      |

### CCCREDIT Scenarios (triggered by `CCAMT`)

| CCAMT       | Scenario              | TRANSUCCESS | TRANRESPERRCODE | Description                                     |
| :---------- | :-------------------- | :---------- | :-------------- | :---------------------------------------------- |
| **`25.00`** | **HAPPY PATH**        | `TRUE`      | `0`             | **Use this for normal successful refund**        |
| `6.00`      | TIMEOUT               | `FALSE`     | `-155`          | Bank/processor timeout                           |
| `7.00`      | RETRYABLE_ERROR       | `FALSE`     | `-153`          | Unable to connect to processor                   |
| `8.00`      | GATEWAY_TIMEOUT       | `FALSE`     | `-155`          | Timed out waiting for response from bank         |
| `9.00`      | AUTO_REVERSED         | `FALSE`     | `-159`          | Auto-reversed                                    |
| `10.00`     | DECLINED              | `FALSE`     | `100`           | Declined                                         |
| Other       | SUCCESS               | `TRUE`      | `0`             | Any amount not in 6.00–10.00 returns success     |

### CCREVERSE Scenarios (triggered by `CCREVERSEAMT`)

| CCREVERSEAMT | Scenario              | TRANSUCCESS | TRANRESPERRCODE | Description                                     |
| :----------- | :-------------------- | :---------- | :-------------- | :---------------------------------------------- |
| **`25.00`**  | **HAPPY PATH**        | `TRUE`      | `0`             | **Use this for normal successful void/reversal** |
| `11.00`      | TIMEOUT               | `FALSE`     | `-155`          | Bank/processor timeout                           |
| `12.00`      | RETRYABLE_ERROR       | `FALSE`     | `-153`          | Unable to connect to processor                   |
| `13.00`      | GATEWAY_TIMEOUT       | `FALSE`     | `-155`          | Timed out waiting for response from bank         |
| `14.00`      | AUTO_REVERSED         | `FALSE`     | `-159`          | Auto-reversed                                    |
| `15.00`      | DECLINED              | `FALSE`     | `100`           | Declined                                         |
| Other        | SUCCESS               | `TRUE`      | `0`             | Any amount not in 11.00–15.00 returns success    |

### PPREQUESTPAYMENT Scenarios (triggered by `RNID` value)

PPREQUESTPAYMENT has no amount field. Instead, set the `RNID` field to one of these exact strings:

| RNID Value                  | Scenario              | TRANSUCCESS | SESSIONID | Description                                    |
| :-------------------------- | :-------------------- | :---------- | :-------- | :--------------------------------------------- |
| **`123456`**                | **HAPPY PATH**        | `TRUE`      | UUID      | **Use this for normal successful iFrame session** |
| `TIMEOUT`                   | TIMEOUT               | `FALSE`     | empty     | Bank/processor timeout. Sleeps `timeout_sleep_seconds` then returns error. |
| `RETRYABLE_ERROR`           | RETRYABLE_ERROR       | `FALSE`     | empty     | Unable to connect to processor                 |
| `GATEWAY_TIMEOUT_RECONCILE` | GATEWAY_TIMEOUT       | `FALSE`     | empty     | Timed out waiting for response from bank       |
| `AUTO_REVERSED`             | AUTO_REVERSED         | `FALSE`     | empty     | Auto-reversed                                  |
| `DECLINED`                  | DECLINED              | `FALSE`     | empty     | Declined                                       |
| Any other value             | SUCCESS               | `TRUE`      | UUID      | Any RNID not in the list above returns success |

## Timeout Behavior

All TIMEOUT scenarios sleep for a **configurable duration** (default: **2 seconds**) then return `TRANSUCCESS=FALSE`.

By default, the mock sleep (2s) is **less than** the payment proxy's HTTP timeout (3s), so the proxy **receives** the error response. This is intentional — in the real world, Tempus almost always responds (even with errors like bank/processor timeout). The proxy needs to correctly handle these error responses. Testing this path is the higher priority.

| Scenario | Mock Sleep | vs Proxy Timeout (3s) | What Proxy Sees | Real-World Equivalent |
| :------- | :--------- | :-------------------- | :-------------- | :-------------------- |
| **B (default)** | 2s (< 3s) | Proxy receives response | `TRANSUCCESS=FALSE`, `-155` | Tempus responds saying the bank/processor timed out |
| **A** | 5s (> 3s) | Proxy times out | Nothing (connection timeout exception) | Tempus completely unresponsive (rare) |

### Fail-Then-Succeed (Retry Testing)

By default, timeout scenarios **always fail** (`timeout_fail_count=0`). To test the Tempus integration retry flow (CCAUTH timeout → CCREVERSE → CCAUTH retry succeeds), follow these steps:

**Step 1 — Prerequisite: set `timeout_fail_count=1` before starting the test**

Via curl:
```bash
curl -X PUT http://localhost:8083/v1/admin/config \
  -H 'Content-Type: application/json' \
  -d '{"timeout_fail_count": 1}'
```

Via Swagger UI (`http://localhost:8083/docs`):
1. Open the **admin** section → `PUT /v1/admin/config`
2. Click **Try it out**
3. Enter the request body: `{"timeout_fail_count": 1}`
4. Click **Execute**

**Step 2 — Send CCAUTH with `CCAMT=1.00` (1st attempt — will fail)**

```bash
curl -X POST http://localhost:8083/v1/mock-gateway/CCAUTH \
  -H 'Content-Type: application/json' \
  -d '{"TRANSACTION": {"RNID": "1234", "RNCERT": "12345678910", "TRANSACTIONTYPE": "CCAUTH", "CCAUTHTYPE": "SALE", "CCAMT": "1.00", "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747", "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd", "TRANIDENT": "0000000001", "ENCODING": "UTF-8"}}'
# Response: TRANSUCCESS=FALSE, TRANRESPERRCODE=-155 (bank/processor timeout)
```

**Step 3 — Send CCREVERSE (payment proxy should do this after a timeout)**

**Step 4 — Retry CCAUTH with the same `CCAMT=1.00` (2nd attempt — will succeed)**

```bash
curl -X POST http://localhost:8083/v1/mock-gateway/CCAUTH \
  -H 'Content-Type: application/json' \
  -d '{"TRANSACTION": {"RNID": "1234", "RNCERT": "12345678910", "TRANSACTIONTYPE": "CCAUTH", "CCAUTHTYPE": "SALE", "CCAMT": "1.00", "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747", "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd", "TRANIDENT": "0000000001", "ENCODING": "UTF-8"}}'
# Response: TRANSUCCESS=TRUE, TRANRESPMESSAGE=APPROVED
```

> **Important:** `CCAMT=1.00` is the trigger amount for the TIMEOUT scenario. The same amount is used for both attempts — the mock tracks the call count internally.

| `timeout_fail_count` | Behavior |
| :------------------- | :------- |
| `0` (default)        | Always fail — every timeout-triggering request returns error |
| `1`                  | Fail once (`CCAMT=1.00`), then succeed on the next call with the same amount |
| `N`                  | Fail N times, then succeed |

> Updating config via PUT resets the call counter. Use `GET /v1/admin/config` to see `_timeout_calls_so_far`.

### Changing Timeout Sleep at Runtime

The sleep duration can be changed **without restarting** the service.

Via curl:
```bash
# View current config
curl http://localhost:8083/v1/admin/config

# Set timeout sleep to 5s (proxy will timeout — simulate Tempus unresponsive)
curl -X PUT http://localhost:8083/v1/admin/config \
  -H 'Content-Type: application/json' \
  -d '{"timeout_sleep_seconds": 5}'

# Reset to default
curl -X PUT http://localhost:8083/v1/admin/config \
  -H 'Content-Type: application/json' \
  -d '{"timeout_sleep_seconds": 2}'
```

Via Swagger UI (`http://localhost:8083/docs`):
1. Open the **admin** section → `PUT /v1/admin/config`
2. Click **Try it out**
3. Enter the request body: `{"timeout_sleep_seconds": 5}`
4. Click **Execute**

### Payment Proxy Service Timeout Configuration

The mock's sleep works in conjunction with the **payment proxy service** (`hatch-pay-payment-proxy-service`) timeout settings:

| Setting | File | Current Value | Notes |
| :------ | :--- | :------------ | :---- |
| `TEMPUS_REQUEST_TIMEOUT_SECONDS` | `app/core/config.py` (line 63) | **3 seconds** | Used by all Tempus API calls (CCAUTH, CCCREDIT, CCREVERSE, CCFORCEAUTH, CCRECEIPTRETRIEVE). Default reduced for testing; original Tempus guidance is 60s. |
| `TEMPUS_CONNECT_TIMEOUT_SECONDS` | `app/core/config.py` (line 64) | **10 seconds** | Defined but not actively used in code yet. |
| `TEMPUS_API_TIMEOUT` | `.env` (line 38) | **10** | Environment variable defined but not referenced in Python code. |

> **Rule of thumb:** Default mock sleep (2s) < proxy timeout (3s) = proxy receives the error response. Increase mock sleep above 3s only when you specifically need to test the "no response" flow.

## Swagger UI (Interactive Testing)

Access the Swagger UI at: `http://localhost:8083/docs`

The `/v1/mock-gateway/{operation}` endpoint provides a **dropdown with 12 pre-built examples**, each with a summary and description:

- CCAUTH: Success, Timeout, Retryable Error (-153), Gateway Timeout (-155), Auto-Reversed (-159), Declined (100)
- CCCREDIT: Success, Timeout
- CCREVERSE: Success, Timeout
- PPREQUESTPAYMENT: Success, Timeout

Select an example from the dropdown, click "Try it out", and execute.

## Transaction Dashboard and Downloads

Access the transaction dashboard at `http://localhost:8083/ui/dashboard`.

The dashboard persists mock gateway transactions when `DATABASE_URL` is configured, which Docker Compose does automatically. It supports filtering by date range, operation, status, and scenario, then downloading matching transactions as CSV or JSON.

Download examples:

```bash
# Download all transactions as CSV
curl -L "http://localhost:8083/ui/api/transactions/download?fmt=csv" -o transactions.csv

# Download one UTC day
curl -L "http://localhost:8083/ui/api/transactions/download?fmt=csv&day=2026-05-17" -o transactions_20260517.csv

# Download a preset period
curl -L "http://localhost:8083/ui/api/transactions/download?fmt=json&period=7d" -o transactions_7d.json

# Download a custom period with additional filters
curl -L "http://localhost:8083/ui/api/transactions/download?fmt=csv&from=2026-05-01T00:00:00&to=2026-05-17T23:59:59&operation=CCAUTH&status=success" -o successful_auths.csv
```

Supported download query parameters:

| Parameter | Values | Notes |
| :-------- | :----- | :---- |
| `fmt` | `csv`, `json` | Defaults to `csv` |
| `day` | `YYYY-MM-DD` | Downloads a single UTC day |
| `period` | `today`, `7d`, `30d`, `all` | Overrides `from` and `to` when present |
| `from` / `to` | ISO datetime or `YYYY-MM-DD` | Custom UTC period |
| `operation` | `CCAUTH`, `CCCREDIT`, `CCREVERSE`, etc. | Optional |
| `status` | `success`, `failed` | Optional |
| `scenario` | `TIMEOUT`, `DECLINED`, etc. | Optional |
| `wallet_type` | `APPLE_PAY`, `GOOGLE_PAY` | Optional |

## Request/Response Format

### Request (all operations use the same wrapper)

```json
{
  "TRANSACTION": {
    "RNID": "1234",
    "RNCERT": "12345678910",
    "TRANSACTIONTYPE": "CCAUTH",
    "CCAUTHTYPE": "SALE",
    "CCAMT": "25.00",
    "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
    "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
    "TRANIDENT": "0000000001",
    "ENCODING": "UTF-8"
  }
}
```

### Success Response (CCAUTH/CCCREDIT/CCREVERSE)

```json
{
  "TRANRESP": {
    "TRANSUCCESS": "TRUE",
    "TRANRESPMESSAGE": "APPROVED",
    "SYSTEMTRACENUM": "8d04adf3",
    "CCAUTHCODE": "123456",
    "AUTHDATE": "02/17/2026 20:40:44",
    "TRANRESPERRCODE": "0"
  }
}
```

### Success Response (PPREQUESTPAYMENT)

```json
{
  "TRANRESP": {
    "RESPTYPE": "PPREQUESTPAYMENTRESP",
    "SESSIONID": "A1B2C3D4-E5F6-7890-ABCD-EF1234567890",
    "SERVERDATE": "02/17/2026",
    "SERVERTIME": "20:40:44",
    "TRANRESPMESSAGE": "",
    "PROFILE": "123456",
    "SYSTEMTRACENUM": "8d04adf3",
    "TRANSUCCESS": "TRUE"
  }
}
```

### Error Response (example: timeout)

```json
{
  "TRANRESP": {
    "TRANSUCCESS": "FALSE",
    "TRANRESPMESSAGE": "NO RESPONSE FROM GATEWAY",
    "SYSTEMTRACENUM": "c35605a2",
    "CCAUTHCODE": "123456",
    "AUTHDATE": "02/17/2026 20:50:23",
    "TRANRESPERRCODE": "-155"
  }
}
```

## Running Locally

### Standard Run

```bash
pip install -r requirements.txt
python -m app.main
```

### Using Docker (recommended)

```bash
# Build
docker build -f cicd/docker/Dockerfile -t hg-hatch-pay-mock-gateway-service .

# Run (port 8083 externally, 8080 internally)
docker run -d --name mock-gateway -p 8083:8080 -e WORKERS=1 hg-hatch-pay-mock-gateway-service
```

### Using Docker Compose

```bash
docker compose -f cicd/docker/compose.yaml up --build
```

The service will be accessible at `http://localhost:8083`.

## CI/CD Deployment

Deployed to **DEV**, **QA**, and **UAT** only (no production) via Bitbucket Pipelines to Google Cloud Run.

Pipeline triggers: `deploy-development`, `deploy-qa`, `deploy-uat`

## Key Differences from Real Tempus

- Does **not** contact any banks or payment processors
- Uses simplified JSON structure mimicking Tempus XML/Key-Value pairs
- Provides a built-in iFrame simulator for end-to-end checkout flow testing
- Timeout scenarios use a configurable sleep (default 2s; real Tempus guidance recommends 60s HTTP timeout)

## Documentation

- [Tempus Integration Review](docs/Tempus_Integration_Review_Document.md) - Full Tempus integration review document with timeout flows and guidance
- [Configuration Guide](docs/configuration_guide.md) - Environment variables and setup
- [CI/CD Guide](docs/cicd_bitbucket.md) - Bitbucket Pipelines and Cloud Run deployment
- [Service Config](docs/mock-gateway-service-config.md) - Service configuration details
