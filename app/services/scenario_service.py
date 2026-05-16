import asyncio
import time
import uuid
from typing import Optional

from app.core.enums import OperationName, MockScenario
from app.core.mock_config import get_config, should_timeout
from app.db.repository import save_transaction
from app.db.session import is_db_available


class ScenarioService:
    # ═══════════════════════════════════════════════════════════════════════
    # Public entry-points — timing wrapper + fire-and-forget persistence
    # ═══════════════════════════════════════════════════════════════════════

    @staticmethod
    async def get_response(
        scenario: Optional[MockScenario],
        operation: OperationName,
        request_data: dict,
    ) -> dict:
        """
        Returns a response body based on the requested scenario.
        Wraps the inner implementation with wall-clock timing and
        non-blocking DB persistence (never delays the gateway response).
        """
        t0 = time.perf_counter()
        response_body = await ScenarioService._get_response_inner(scenario, operation, request_data)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        if is_db_available():
            asyncio.create_task(
                asyncio.to_thread(
                    save_transaction,
                    operation=operation.value,
                    scenario=scenario.value if scenario else None,
                    request_payload=request_data,
                    response_payload=response_body,
                    processing_time_ms=elapsed_ms,
                    wallet_type=None,
                )
            )

        return response_body

    @staticmethod
    async def get_wallet_response(scenario: Optional[MockScenario], request_data: dict) -> dict:
        """
        Returns a flat key=value dict for wallet CCAUTH (Apple Pay / Google Pay).

        The response is encoded as application/x-www-form-urlencoded by the router,
        matching the real Tempus response format so the replit backend can use
        identical fetch code against both the mock and real Tempus.
        """
        t0 = time.perf_counter()
        response = await ScenarioService._get_wallet_response_inner(scenario, request_data)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        if is_db_available():
            reptype = request_data.get("REPTYPE", "WALLET")
            if "apple" in reptype.lower():
                wallet_type = "APPLE_PAY"
            elif "google" in reptype.lower():
                wallet_type = "GOOGLE_PAY"
            else:
                wallet_type = reptype
            asyncio.create_task(
                asyncio.to_thread(
                    save_transaction,
                    operation="CCAUTH",
                    scenario=scenario.value if scenario else None,
                    request_payload=request_data,
                    response_payload=response,
                    processing_time_ms=elapsed_ms,
                    wallet_type=wallet_type,
                )
            )

        return response

    # ═══════════════════════════════════════════════════════════════════════
    # Inner implementations (original gateway logic, unchanged)
    # ═══════════════════════════════════════════════════════════════════════

    @staticmethod
    async def _get_response_inner(
        scenario: Optional[MockScenario],
        operation: OperationName,
        request_data: dict,
    ) -> dict:
        # PPREQUESTPAYMENT has a different response structure
        if operation == OperationName.PPREQUESTPAYMENT:
            return await ScenarioService._get_pprequestpayment_response(scenario, request_data)

        # Default success response for payment operations
        response_body = {
            "TRANRESP": {
                "TRANSUCCESS": "TRUE",
                "TRANRESPMESSAGE": "APPROVED",
                "SYSTEMTRACENUM": str(uuid.uuid4())[:8],
                "CCAUTHCODE": "123456",
                "AUTHDATE": time.strftime('%m/%d/%Y %H:%M:%S'),
                "TRANRESPERRCODE": "0"
            }
        }

        if scenario == MockScenario.TIMEOUT:
            if should_timeout():
                sleep_seconds = get_config()["timeout_sleep_seconds"]
                print(f"Simulating timeout for {operation}... sleeping {sleep_seconds}s")
                await asyncio.sleep(sleep_seconds)
                response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
                response_body["TRANRESP"]["TRANRESPMESSAGE"] = "NO RESPONSE FROM GATEWAY"
                response_body["TRANRESP"]["TRANRESPERRCODE"] = "-155"
                return response_body
            else:
                print(f"Timeout fail_count exhausted for {operation}. Returning success (retry scenario).")
                return response_body

        if scenario == MockScenario.RETRYABLE_ERROR:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "UNABLE TO CONNECT TO PROCESSOR"
            response_body["TRANRESP"]["TRANRESPERRCODE"] = "-153"
            return response_body

        if scenario == MockScenario.GATEWAY_TIMEOUT_RECONCILE:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "TIMED OUT WAITING FOR RESPONSE"
            response_body["TRANRESP"]["TRANRESPERRCODE"] = "-155"
            return response_body

        if scenario == MockScenario.AUTO_REVERSED:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "AUTO-REVERSED"
            response_body["TRANRESP"]["TRANRESPERRCODE"] = "-159"
            return response_body

        if scenario == MockScenario.DECLINED:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "DECLINED"
            response_body["TRANRESP"]["TRANRESPERRCODE"] = "100"
            return response_body

        # Special handling for REVERSE (VOID)
        if operation == OperationName.CCREVERSE:
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "REVERSED SUCCESSFULLY"

        # Special handling for REFUND
        if operation == OperationName.CCCREDIT:
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "REFUNDED SUCCESSFULLY"

        # Special handling for INQUIRY
        if operation == OperationName.CCRECEIPTRETRIEVE:
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "RECEIPT RETRIEVED"
            response_body["TRANRESP"]["ORIGINAL_TRANSACTION"] = {
                "TRANSUCCESS": "TRUE",
                "CCAUTHCODE": "123456"
            }

        return response_body

    @staticmethod
    async def _get_wallet_response_inner(
        scenario: Optional[MockScenario],
        request_data: dict,
    ) -> dict:
        reptype = request_data.get("REPTYPE", "WALLET")
        has_token = request_data.get("HAS_WALLETTOKEN", False)

        response = {
            "TRANSUCCESS": "TRUE",
            "TRANRESPMESSAGE": "APPROVED",
            "SYSTEMTRACENUM": str(uuid.uuid4())[:8],
            "CCAUTHCODE": "123456",
            "AUTHDATE": time.strftime('%m/%d/%Y %H:%M:%S'),
            "TRANRESPERRCODE": "0",
            "REPTYPE": reptype,
            "WALLETTOKEN_RECEIVED": "TRUE" if has_token else "FALSE",
        }

        if scenario == MockScenario.TIMEOUT:
            if should_timeout():
                sleep_seconds = get_config()["timeout_sleep_seconds"]
                print(f"Simulating wallet CCAUTH timeout ({reptype})... sleeping {sleep_seconds}s")
                await asyncio.sleep(sleep_seconds)
                response["TRANSUCCESS"] = "FALSE"
                response["TRANRESPMESSAGE"] = "NO RESPONSE FROM GATEWAY"
                response["TRANRESPERRCODE"] = "-155"
                response["CCAUTHCODE"] = ""
                return response
            else:
                print(f"Timeout fail_count exhausted for wallet CCAUTH. Returning success (retry scenario).")
                return response

        if scenario == MockScenario.RETRYABLE_ERROR:
            response["TRANSUCCESS"] = "FALSE"
            response["TRANRESPMESSAGE"] = "UNABLE TO CONNECT TO PROCESSOR"
            response["TRANRESPERRCODE"] = "-153"
            response["CCAUTHCODE"] = ""
            return response

        if scenario == MockScenario.GATEWAY_TIMEOUT_RECONCILE:
            response["TRANSUCCESS"] = "FALSE"
            response["TRANRESPMESSAGE"] = "TIMED OUT WAITING FOR RESPONSE"
            response["TRANRESPERRCODE"] = "-155"
            response["CCAUTHCODE"] = ""
            return response

        if scenario == MockScenario.AUTO_REVERSED:
            response["TRANSUCCESS"] = "FALSE"
            response["TRANRESPMESSAGE"] = "AUTO-REVERSED"
            response["TRANRESPERRCODE"] = "-159"
            response["CCAUTHCODE"] = ""
            return response

        if scenario == MockScenario.DECLINED:
            response["TRANSUCCESS"] = "FALSE"
            response["TRANRESPMESSAGE"] = "DECLINED"
            response["TRANRESPERRCODE"] = "100"
            response["CCAUTHCODE"] = ""
            return response

        return response

    @staticmethod
    async def _get_pprequestpayment_response(
        scenario: Optional[MockScenario],
        request_data: dict,
    ) -> dict:
        """
        Returns a PPREQUESTPAYMENT response matching real Tempus PPREQUESTPAYMENTRESP structure.
        """
        transaction = request_data.get('TRANSACTION', {})
        profile = transaction.get('RNID', '408105')

        response_body = {
            "TRANRESP": {
                "RESPTYPE": "PPREQUESTPAYMENTRESP",
                "SESSIONID": str(uuid.uuid4()).upper(),
                "SERVERDATE": time.strftime('%m/%d/%Y'),
                "SERVERTIME": time.strftime('%H:%M:%S'),
                "TRANRESPMESSAGE": "",
                "PROFILE": profile,
                "SYSTEMTRACENUM": str(uuid.uuid4())[:8],
                "TRANSUCCESS": "TRUE"
            }
        }

        if scenario == MockScenario.TIMEOUT:
            if should_timeout():
                sleep_seconds = get_config()["timeout_sleep_seconds"]
                print(f"Simulating timeout for PPREQUESTPAYMENT... sleeping {sleep_seconds}s")
                await asyncio.sleep(sleep_seconds)
                response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
                response_body["TRANRESP"]["TRANRESPMESSAGE"] = "NO RESPONSE FROM GATEWAY"
                response_body["TRANRESP"]["SESSIONID"] = ""
                return response_body
            else:
                print(f"Timeout fail_count exhausted for PPREQUESTPAYMENT. Returning success (retry scenario).")
                return response_body

        if scenario == MockScenario.RETRYABLE_ERROR:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "UNABLE TO CONNECT TO PROCESSOR"
            response_body["TRANRESP"]["SESSIONID"] = ""
            return response_body

        if scenario == MockScenario.GATEWAY_TIMEOUT_RECONCILE:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "TIMED OUT WAITING FOR RESPONSE"
            response_body["TRANRESP"]["SESSIONID"] = ""
            return response_body

        if scenario == MockScenario.AUTO_REVERSED:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "AUTO-REVERSED"
            response_body["TRANRESP"]["SESSIONID"] = ""
            return response_body

        if scenario == MockScenario.DECLINED:
            response_body["TRANRESP"]["TRANSUCCESS"] = "FALSE"
            response_body["TRANRESP"]["TRANRESPMESSAGE"] = "DECLINED"
            response_body["TRANRESP"]["SESSIONID"] = ""
            return response_body

        return response_body
