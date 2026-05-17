from fastapi import APIRouter, Request, Header, Path, Body, Form
from fastapi.responses import HTMLResponse, Response
import urllib.parse
import uuid
from typing import Optional, Annotated, Any
from pydantic import BaseModel
from app.core.enums import OperationName, MockScenario
from app.core.mock_config import get_config, update_config
from app.services.scenario_service import ScenarioService

router = APIRouter(tags=["v1"])


class TransactionFields(BaseModel):
    """Fields inside the TRANSACTION object. All optional since different operations use different fields."""
    RNID: Optional[str] = None
    RNCERT: Optional[str] = None
    TRANSACTIONTYPE: Optional[str] = None
    CCAUTHTYPE: Optional[str] = None
    CCAMT: Optional[str] = None
    CCREVERSEAMT: Optional[str] = None
    REPTOKEN: Optional[str] = None
    TRANIDENTGUID: Optional[str] = None
    CCTRANIDENTGUID: Optional[str] = None
    CCLOOKUPTRANIDENTGUID: Optional[str] = None
    TRANIDENT: Optional[str] = None
    ENCODING: Optional[str] = None
    TXNAUTH: Optional[str] = None
    AUTHENTICATETILL: Optional[str] = None
    REPMERCHANTTOKENIDENT: Optional[str] = None
    DATE: Optional[str] = None

    model_config = {"extra": "allow"}


class PaymentRequest(BaseModel):
    """Request body for all payment operations."""
    TRANSACTION: TransactionFields

    model_config = {
        "json_schema_extra": {
            "examples": [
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
            ]
        }
    }


CCAUTH_EXAMPLE = {
    "summary": "CCAUTH - Success (Happy Path, CCAMT=25.00)",
    "description": "Happy path: Authorize + Capture. CCAMT=25.00 is the standard happy path amount. Any amount outside 1.00–5.00 returns TRANSUCCESS=TRUE.",
    "value": {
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
}

CCAUTH_TIMEOUT_EXAMPLE = {
    "summary": "CCAUTH - Timeout (CCAMT=1.00)",
    "description": "Simulates Tempus not responding in time. Sleeps for configurable duration (default 2s, change via /v1/admin/config) then returns TRANSUCCESS=FALSE. Payment proxy treats timeout as failure and should initiate CCREVERSE.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCAUTH",
            "CCAUTHTYPE": "SALE",
            "CCAMT": "1.00",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCAUTH_RETRYABLE_EXAMPLE = {
    "summary": "CCAUTH - Error -153 (CCAMT=2.00)",
    "description": "UNABLE TO CONNECT TO PROCESSOR. Tempus could not reach the bank gateway.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCAUTH",
            "CCAUTHTYPE": "SALE",
            "CCAMT": "2.00",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCAUTH_GATEWAY_TIMEOUT_EXAMPLE = {
    "summary": "CCAUTH - Error -155 (CCAMT=3.00)",
    "description": "TIMED OUT WAITING FOR RESPONSE. Tempus connected to bank but bank did not respond.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCAUTH",
            "CCAUTHTYPE": "SALE",
            "CCAMT": "3.00",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCAUTH_AUTO_REVERSED_EXAMPLE = {
    "summary": "CCAUTH - Error -159 (CCAMT=4.00)",
    "description": "AUTO-REVERSED. Tempus automatically reversed the transaction due to an issue.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCAUTH",
            "CCAUTHTYPE": "SALE",
            "CCAMT": "4.00",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCAUTH_DECLINED_EXAMPLE = {
    "summary": "CCAUTH - Declined 100 (CCAMT=5.00)",
    "description": "Card declined by issuing bank. TRANRESPERRCODE=100, TRANSUCCESS=FALSE.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCAUTH",
            "CCAUTHTYPE": "SALE",
            "CCAMT": "5.00",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "TRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCCREDIT_EXAMPLE = {
    "summary": "CCCREDIT - Success (Happy Path, CCAMT=25.00)",
    "description": "Happy path: Refund transaction. CCAMT=25.00 is the standard happy path amount. Any amount outside 6.00–10.00 returns TRANSUCCESS=TRUE.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCCREDIT",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "CCAMT": "25.00",
            "CCLOOKUPTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCCREDIT_TIMEOUT_EXAMPLE = {
    "summary": "CCCREDIT - Timeout (CCAMT=6.00)",
    "description": "Simulates Tempus not responding for a refund. Sleeps for configurable duration (default 2s, change via /v1/admin/config) then returns TRANSUCCESS=FALSE. Payment proxy treats timeout as failure.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCCREDIT",
            "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
            "CCAMT": "6.00",
            "CCLOOKUPTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "ENCODING": "UTF-8"
        }
    }
}

CCREVERSE_EXAMPLE = {
    "summary": "CCREVERSE - Success (Happy Path, CCREVERSEAMT=25.00)",
    "description": "Happy path: Void/reversal transaction. CCREVERSEAMT=25.00 is the standard happy path amount. Any amount outside 11.00–15.00 returns TRANSUCCESS=TRUE.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCREVERSE",
            "CCTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "CCREVERSEAMT": "25.00",
            "ENCODING": "UTF-8"
        }
    }
}

CCREVERSE_TIMEOUT_EXAMPLE = {
    "summary": "CCREVERSE - Timeout (CCREVERSEAMT=11.00)",
    "description": "Simulates Tempus not responding for a void. Sleeps for configurable duration (default 2s, change via /v1/admin/config) then returns TRANSUCCESS=FALSE. Payment proxy treats timeout as failure.",
    "value": {
        "TRANSACTION": {
            "RNID": "1234",
            "RNCERT": "12345678910",
            "TRANSACTIONTYPE": "CCREVERSE",
            "CCTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
            "TRANIDENT": "0000000001",
            "CCREVERSEAMT": "11.00",
            "ENCODING": "UTF-8"
        }
    }
}

PPREQUESTPAYMENT_EXAMPLE = {
    "summary": "PPREQUESTPAYMENT - Success (Happy Path, RNID=123456)",
    "description": "Happy path: iFrame session request. RNID=123456 is the standard happy path value. Any RNID that is not a reserved keyword (TIMEOUT, RETRYABLE_ERROR, etc.) returns TRANSUCCESS=TRUE with a SESSIONID.",
    "value": {
        "TRANSACTION": {
            "RNID": "123456",
            "RNCERT": "MOCK_CERT",
            "TRANSACTIONTYPE": "PPREQUESTPAYMENT",
            "TXNAUTH": "8E8FEA9BDE29F79AA256799018F1EA66A3F8843B6E1C878A291B151E6FFD64A1",
            "AUTHENTICATETILL": "2026-11-20T14:18:34.550-05:00Z",
            "REPMERCHANTTOKENIDENT": "e942d2ae04e8438189b48c4614d8ba9520251120141834",
            "DATE": "20261120"
        }
    }
}

PPREQUESTPAYMENT_TIMEOUT_EXAMPLE = {
    "summary": "PPREQUESTPAYMENT - Timeout (RNID=TIMEOUT)",
    "description": "Simulates Tempus not responding for iFrame session. Sleeps for configurable duration (default 2s, change via /v1/admin/config) then returns TRANSUCCESS=FALSE with empty SESSIONID. Set RNID=TIMEOUT to trigger.",
    "value": {
        "TRANSACTION": {
            "RNID": "TIMEOUT",
            "RNCERT": "MOCK_CERT",
            "TRANSACTIONTYPE": "PPREQUESTPAYMENT",
            "TXNAUTH": "8E8FEA9BDE29F79AA256799018F1EA66A3F8843B6E1C878A291B151E6FFD64A1",
            "AUTHENTICATETILL": "2026-11-20T14:18:34.550-05:00Z",
            "REPMERCHANTTOKENIDENT": "e942d2ae04e8438189b48c4614d8ba9520251120141834",
            "DATE": "20261120"
        }
    }
}


@router.get("/")
async def root():
    """
    Root endpoint to verify service is running.
    """
    return {
        "status": "online",
        "service": "Hatch Pay Mock Gateway Service",
        "documentation": "Check /docs for API documentation or docs/configuration_guide.md",
        "endpoints": {
            "payment_operations": "POST /{operation} (e.g. /CCAUTH)",
            "tokenization": "POST /v1/tokenization",
            "iframe_session": "POST /v1/iframe-session",
            "iframe_page": "GET /v1/iframe",
            "admin_config": "GET/PUT /v1/admin/config"
        }
    }


class MockConfigUpdate(BaseModel):
    """Request body for updating mock gateway runtime configuration."""
    timeout_sleep_seconds: Optional[int] = None
    timeout_fail_count: Optional[int] = None

    model_config = {
        "json_schema_extra": {
            "examples": [{"timeout_sleep_seconds": 2, "timeout_fail_count": 1}]
        }
    }


@router.get("/v1/admin/config", tags=["admin"])
async def get_mock_config():
    """
    Returns the current runtime configuration of the mock gateway.

    - **timeout_sleep_seconds**: How long TIMEOUT scenarios sleep (default: 2s).
    - **timeout_fail_count**: How many times TIMEOUT scenarios fail before returning success (default: 0 = always fail).
    - **_timeout_calls_so_far**: Read-only counter showing how many timeout calls have been made since last config update.
    """
    return get_config()


@router.put("/v1/admin/config", tags=["admin"])
async def update_mock_config(body: MockConfigUpdate):
    """
    Updates runtime configuration. Changes take effect immediately (no restart needed).
    Updating config also resets the timeout call counter.

    - **timeout_sleep_seconds**: How long TIMEOUT scenarios sleep before responding (default: 2).
      Set higher than the proxy's timeout (3s) to simulate Tempus unresponsive,
      or lower to let the proxy receive the error response.
    - **timeout_fail_count**: Number of times TIMEOUT scenarios should fail before succeeding (default: 0).
      Set to 0 for always-fail (default). Set to 1 for fail-once-then-succeed (retry testing).
      Set to N for fail-N-times-then-succeed.
    """
    updates = body.model_dump(exclude_none=True)
    return update_config(updates)


@router.post(
    "/v1/mock-gateway/wallet-ccauth",
    response_class=Response,
    include_in_schema=False,
)
async def handle_wallet_ccauth_route(
    RNID: Annotated[str, Form(description="Tempus merchant RNID")] = "mock_rnid",
    RNCERT: Annotated[str, Form(description="Tempus RNCERT credential")] = "mock_rncert",
    TRANSTYPE: Annotated[str, Form(description="Transaction type - should be CCAUTH")] = "CCAUTH",
    REPTYPE: Annotated[str, Form(description="Wallet type: APPLEPAY or GOOGLEPAY")] = "GOOGLEPAY",
    AMOUNT: Annotated[str, Form(description="Amount in cents as integer string, e.g. '2500' for $25.00")] = "2500",
    CURRENCY: Annotated[str, Form(description="ISO 4217 currency code")] = "USD",
    WALLETTOKEN: Annotated[Optional[str], Form(description="Encrypted wallet token from Apple/Google Pay")] = None,
):
    return await _handle_wallet_ccauth_impl(
        RNID=RNID,
        RNCERT=RNCERT,
        TRANSTYPE=TRANSTYPE,
        REPTYPE=REPTYPE,
        AMOUNT=AMOUNT,
        CURRENCY=CURRENCY,
        WALLETTOKEN=WALLETTOKEN,
    )


@router.post("/v1/mock-gateway/{operation}")
async def handle_payment_operation(
    operation: Annotated[OperationName, Path(description="The Tempus payment operation to perform")],
    body: Annotated[PaymentRequest, Body(
        openapi_examples={
            "CCAUTH_success": CCAUTH_EXAMPLE,
            "CCAUTH_timeout": CCAUTH_TIMEOUT_EXAMPLE,
            "CCAUTH_retryable_error": CCAUTH_RETRYABLE_EXAMPLE,
            "CCAUTH_gateway_timeout": CCAUTH_GATEWAY_TIMEOUT_EXAMPLE,
            "CCAUTH_auto_reversed": CCAUTH_AUTO_REVERSED_EXAMPLE,
            "CCAUTH_declined": CCAUTH_DECLINED_EXAMPLE,
            "CCCREDIT_success": CCCREDIT_EXAMPLE,
            "CCCREDIT_timeout": CCCREDIT_TIMEOUT_EXAMPLE,
            "CCREVERSE_success": CCREVERSE_EXAMPLE,
            "CCREVERSE_timeout": CCREVERSE_TIMEOUT_EXAMPLE,
            "PPREQUESTPAYMENT_success": PPREQUESTPAYMENT_EXAMPLE,
            "PPREQUESTPAYMENT_timeout": PPREQUESTPAYMENT_TIMEOUT_EXAMPLE,
        }
    )],
):
    """
    Handles Tempus payment operations (e.g., /CCAUTH, /CCREVERSE, /PPREQUESTPAYMENT).

    Scenarios are triggered by:
    - CCAMT for CCAUTH (1.0=TIMEOUT, 2.0=-153, 3.0=-155, 4.0=-159, 5.0=DECLINED)
    - CCAMT for CCCREDIT (6.0=TIMEOUT, 7.0=-153, 8.0=-155, 9.0=-159, 10.0=DECLINED)
    - CCREVERSEAMT for CCREVERSE (11.0=TIMEOUT, 12.0=-153, 13.0=-155, 14.0=-159, 15.0=DECLINED)
    - RNID for PPREQUESTPAYMENT (TIMEOUT, RETRYABLE_ERROR, GATEWAY_TIMEOUT_RECONCILE, AUTO_REVERSED, DECLINED)
    """
    request_data = body.model_dump(exclude_none=True)

    scenario = None
    transaction = request_data.get('TRANSACTION', {})

    if operation == OperationName.PPREQUESTPAYMENT:
        # PPREQUESTPAYMENT has no amount field; use RNID to trigger scenarios
        rnid = transaction.get('RNID', '')
        scenario = _resolve_scenario_from_rnid(rnid)
    else:
        # For CCREVERSE, use CCREVERSEAMT; for others, use CCAMT
        if operation == OperationName.CCREVERSE:
            raw_amount = transaction.get('CCREVERSEAMT', '0')
        else:
            raw_amount = transaction.get('CCAMT', '0')

        try:
            normalized_amount = float(raw_amount)
        except (ValueError, TypeError):
            normalized_amount = 0.0

        if operation == OperationName.CCAUTH:
            match normalized_amount:
                case 1.0:
                    scenario = MockScenario.TIMEOUT
                case 2.0:
                    scenario = MockScenario.RETRYABLE_ERROR
                case 3.0:
                    scenario = MockScenario.GATEWAY_TIMEOUT_RECONCILE
                case 4.0:
                    scenario = MockScenario.AUTO_REVERSED
                case 5.0:
                    scenario = MockScenario.DECLINED
                case _:
                    pass

        elif operation == OperationName.CCCREDIT:
            match normalized_amount:
                case 6.0:
                    scenario = MockScenario.TIMEOUT
                case 7.0:
                    scenario = MockScenario.RETRYABLE_ERROR
                case 8.0:
                    scenario = MockScenario.GATEWAY_TIMEOUT_RECONCILE
                case 9.0:
                    scenario = MockScenario.AUTO_REVERSED
                case 10.0:
                    scenario = MockScenario.DECLINED
                case _:
                    pass

        elif operation == OperationName.CCREVERSE:
            match normalized_amount:
                case 11.0:
                    scenario = MockScenario.TIMEOUT
                case 12.0:
                    scenario = MockScenario.RETRYABLE_ERROR
                case 13.0:
                    scenario = MockScenario.GATEWAY_TIMEOUT_RECONCILE
                case 14.0:
                    scenario = MockScenario.AUTO_REVERSED
                case 15.0:
                    scenario = MockScenario.DECLINED
                case _:
                    pass

    print(f"Received {operation} request. Scenario: {scenario if scenario is not None else 'None'}")

    response_body = await ScenarioService.get_response(scenario, operation, request_data)

    return response_body


@router.post(
    "/v1/mock-gateway/wallet-ccauth",
    response_class=Response,
    tags=["wallet"],
    summary="Wallet CCAUTH — Apple Pay / Google Pay",
    description="""
Mirrors the real Tempus wallet CCAUTH endpoint surface.

**Request format:** `application/x-www-form-urlencoded`
**Response format:** `application/x-www-form-urlencoded` (same as real Tempus)

This lets the replit backend (`payments.ts`) use identical `fetch` code for both the mock and real Tempus —
only the base URL changes.

### Scenario triggers (AMOUNT in cents)

| AMOUNT | Scenario |
|--------|----------|
| 100 | Timeout (sleeps, then TRANSUCCESS=FALSE) |
| 200 | Retryable error (-153 UNABLE TO CONNECT TO PROCESSOR) |
| 300 | Gateway timeout (-155 TIMED OUT WAITING FOR RESPONSE) |
| 400 | Auto-reversed (-159 AUTO-REVERSED) |
| 500 | Declined (100 DECLINED) |
| anything else | Success (TRANSUCCESS=TRUE, CCAUTHCODE=123456) |

### WALLETTOKEN
The mock accepts any non-empty string. It does **not** decrypt or validate the token
(Apple/Google network keys are required for real decryption). The token is logged
server-side and its presence is confirmed in the response via `WALLETTYPE`.
""",
)
async def _handle_wallet_ccauth_impl(
    RNID: Annotated[str, Form(description="Tempus merchant RNID")] = "mock_rnid",
    RNCERT: Annotated[str, Form(description="Tempus RNCERT credential")] = "mock_rncert",
    TRANSTYPE: Annotated[str, Form(description="Transaction type — should be CCAUTH")] = "CCAUTH",
    REPTYPE: Annotated[str, Form(description="Wallet type: APPLEPAY or GOOGLEPAY")] = "GOOGLEPAY",
    AMOUNT: Annotated[str, Form(description="Amount in cents as integer string, e.g. '2500' for $25.00")] = "2500",
    CURRENCY: Annotated[str, Form(description="ISO 4217 currency code")] = "USD",
    WALLETTOKEN: Annotated[Optional[str], Form(description="Encrypted wallet token from Apple/Google Pay")] = None,
):
    try:
        amount_cents = int(AMOUNT)
    except (ValueError, TypeError):
        amount_cents = 0

    scenario = None
    match amount_cents:
        case 100:
            scenario = MockScenario.TIMEOUT
        case 200:
            scenario = MockScenario.RETRYABLE_ERROR
        case 300:
            scenario = MockScenario.GATEWAY_TIMEOUT_RECONCILE
        case 400:
            scenario = MockScenario.AUTO_REVERSED
        case 500:
            scenario = MockScenario.DECLINED

    has_token = bool(WALLETTOKEN and WALLETTOKEN.strip())
    print(
        f"Wallet CCAUTH — REPTYPE={REPTYPE} AMOUNT={AMOUNT} CURRENCY={CURRENCY} "
        f"WALLETTOKEN={'present' if has_token else 'MISSING'} "
        f"Scenario={scenario.value if scenario else 'SUCCESS'}"
    )

    request_data = {
        "RNID": RNID,
        "RNCERT": RNCERT,
        "TRANSTYPE": TRANSTYPE,
        "REPTYPE": REPTYPE,
        "AMOUNT": AMOUNT,
        "CURRENCY": CURRENCY,
        "HAS_WALLETTOKEN": has_token,
    }

    result = await ScenarioService.get_wallet_response(scenario, request_data)
    content = urllib.parse.urlencode(result)
    return Response(content=content, media_type="application/x-www-form-urlencoded")


class ApplePayValidateMerchantRequest(BaseModel):
    validationURL: str
    merchantIdentifier: Optional[str] = None
    displayName: Optional[str] = None


@router.post(
    "/v1/apple-pay/validate-merchant",
    tags=["wallet"],
    summary="Apple Pay — Mock Merchant Validation",
    description="""
Mock Apple Pay merchant validation endpoint.

In production this endpoint proxies to Apple's servers using a Tempus-issued
merchant certificate (mTLS). Here it returns a plausible-looking opaque session
object that the browser can pass directly to `session.completeMerchantValidation()`.

The `validationURL` field is logged server-side but not actually contacted.
""",
)
async def apple_pay_validate_merchant(body: ApplePayValidateMerchantRequest):
    import time
    now_ms = int(time.time() * 1000)
    session_id = uuid.uuid4().hex
    print(f"Apple Pay validate-merchant — validationURL: {body.validationURL}")
    return {
        "epochTimestamp": now_ms,
        "expiresAt": now_ms + 3_600_000,
        "merchantSessionIdentifier": f"SSH{session_id[:24].upper()}",
        "nonce": session_id[24:40],
        "merchantIdentifier": body.merchantIdentifier or "mock.merchant.hatchpay",
        "domainName": "localhost",
        "displayName": body.displayName or "HatchPay Mock",
        "signature": "mock_signature_" + session_id,
        "operationalAnalyticsIdentifier": "HatchPay:mock:0",
        "retries": 0,
        "pspId": "mock_psp_" + session_id[:8],
    }


def _resolve_scenario_from_rnid(rnid: str) -> Optional[MockScenario]:
    """Maps RNID values to mock scenarios for PPREQUESTPAYMENT."""
    scenario_map = {
        "TIMEOUT": MockScenario.TIMEOUT,
        "RETRYABLE_ERROR": MockScenario.RETRYABLE_ERROR,
        "GATEWAY_TIMEOUT_RECONCILE": MockScenario.GATEWAY_TIMEOUT_RECONCILE,
        "AUTO_REVERSED": MockScenario.AUTO_REVERSED,
        "DECLINED": MockScenario.DECLINED,
    }
    return scenario_map.get(rnid)

@router.post("/v1/tokenization")
async def handle_tokenization(
    request: Request
):
    """
    Mocks the tokenization endpoint.
    """

    return {
        "cc_token": f"mock_token_{str(uuid.uuid4())[:12]}",
        "last_four": "1111",
        "card_type": "VISA",
        "expiry_month": "12",
        "expiry_year": "2030"
    }

@router.post("/v1/mock-gateway/iframe-session")
async def create_iframe_session(request: Request):
    """
    Mocks the Tempus iFrame session creation.
    """
    try:
        request_data = await request.json()
        refer_url = request_data.get("TRANSACTION", {}).get("REFERURL", "http://localhost:8080/callback")
    except:
        refer_url = "http://localhost:8080/callback"

    session_id = str(uuid.uuid4())
    print(f"Created iFrame session: {session_id}, Refer URL: {refer_url}")

    return {
        "TRANRESP": {
            "TRANSUCCESS": "TRUE",
            "IFRAME_URL": f"http://localhost:8083/v1/iframe?session_id={session_id}&refer_url={refer_url}",
            "SESSIONID": session_id
        }
    }

@router.get("/v1/mock-gateway/iframe", response_class=HTMLResponse)
async def get_iframe(refer_url: str = "http://localhost:8080/callback", session_id: str = "mock-session"):
    """
    Mocks the Tempus iFrame page.
    """
    return f"""
    <html>
        <head>
            <title>Mock Tempus iFrame</title>
            <style>
                body {{ font-family: sans-serif; background: #f0f0f0; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }}
                .card {{ border: 2px solid #ccc; padding: 20px; background: white; border-radius: 8px; width: 350px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                input {{ width: 100%; margin-bottom: 12px; padding: 10px; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }}
                button {{ width: 100%; background: #007bff; color: white; border: none; padding: 12px; border-radius: 4px; cursor: pointer; font-weight: bold; }}
                button:hover {{ background: #0056b3; }}
                .row {{ display: flex; gap: 10px; }}
            </style>
        </head>
        <body>
            <div class="card">
                <h3>Tempus Mock Payment</h3>
                <p style="font-size: 12px; color: #666;">Session: {session_id}</p>
                <form action="{refer_url}" method="POST">
                    <input type="hidden" name="session_id" value="{session_id}">
                    <input type="text" name="cc_number" placeholder="Card Number (mock)" value="4111 1111 1111 1111">
                    <div class="row">
                        <input type="text" name="expiry" placeholder="MM/YY" value="12/30">
                        <input type="text" name="cvv" placeholder="CVV" value="123">
                    </div>
                    <button type="submit">
                        Complete Payment
                    </button>
                </form>
                <div style="margin-top: 15px; text-align: center;">
                    <a href="{refer_url}?status=cancel" style="font-size: 12px; color: #dc3545; text-decoration: none;">Cancel and Return</a>
                </div>
            </div>
        </body>
    </html>
    """
