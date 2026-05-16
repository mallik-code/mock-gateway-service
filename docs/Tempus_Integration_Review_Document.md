# Tempus Integration Review Document

**Purpose:** The purpose of this document is for an integrator to document their workflows so that Tempus can review all flows and requests/responses implemented to ensure that a merchant has implemented with the best guidance by Tempus.

## Revision History

| Date       | Version      | Comments              | Author(s)                                                        |
|------------|--------------|-----------------------|------------------------------------------------------------------|
| 2026-01-08 | 1.00.0001    | Initial draft document | Matthew Ainsworth, Amelia Spell, Bennett Scott, Jakob Taylor     |
| 2026-01-22 |              | First Tempus Review   | Jeremy Grace                                                     |

---

## Table of Contents

- [Workflow Diagrams](#workflow-diagrams)
- [User Stories](#user-stories)
  - [User Story #1: CCAUTH SALE (Authorize + Capture)](#user-story-1)
  - [User Story #2: CCCREDIT (Refund)](#user-story-2)
  - [User Story #3: CCREVERSE (Void)](#user-story-3)
  - [User Story #4: PPREQUESTPAYMENT](#user-story-4)

---

## Workflow Diagrams

### Diagram of Integrator Workflow

**Instructions:** An integrator can create a high-level diagram of the workflows that have been developed including all interactions and transaction types with Tempus.

**Purpose:** This section serves to provide a high-level summary of the integration that an integrator has built. This helps Tempus visually understand a merchant's solution if they already have built diagrams.

**Diagram of Integrator Workflows:** N/A

---

## User Stories

**Instructions:** For each solution that the integrator has implemented, fill out the table below with all transaction types that could be sent in that workflow.

**What is a solution?**
For the purposes of this document, a solution is considered as a unique integration point to a Tempus front end product or web service.

**Example of Separate Solutions:** An integrator may code to the Tempus iFrame and to the Tempus Terminal Edition Pin Pad Software, however, since these two solutions are separate and do not interconnect, they should be documented separately.
- Document #1: Integration to the Tempus Pin Pad and Gateway (specific to the terminal workflow)
- Document #2: Integration to the Tempus iFrame and Gateway (specific to the iFrame workflow)

**Purpose:** This section ensures that Tempus has a documented list of transaction types that could be called out in specific flows and how the integrator is handling timeout scenarios when the integrator's application does not receive a response.

| User Story # | User Story | Transaction Type | Description |
|--------------|-----------|------------------|-------------|
| 1 | User is presented an iFrame to enter credit card details. Card is tokenized and then sent to the payment API for auth + capture. | CCAUTH SALE (Authorize + Capture) | Funds should be captured shortly after the credit card is tokenized. |
| 2 | Back office staff need to process a refund for a transaction that was already captured. | CCCREDIT (Refund) | Customer will receive funds back due to the credit posted to their account. |
| 3 | Back office staff need to cancel a charge processed before funds have been captured. | CCREVERSE (Void) | Charge will be cancelled. |

---

## User Story #1

**High Level Description:** User can make credit card transactions with the merchant.

**Example Use Case:** User is presented an iFrame to enter credit card details. Card is tokenized and then sent to the payment API for auth + capture.

### Transaction Type #1: CCAUTH SALE (Authorize + Capture)

**Example Use Case:** User is presented an iFrame to enter credit card details. Card is tokenized and then sent to the payment API for auth + capture.

**Link to Duplicate Transaction Type Documentation:** N/A

### Transaction Type Specific Request Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| RNID | Used to send transaction to the Tempus Payment Gateway |
| RNCERT | Used to secure and authenticate the connection with its API |
| TRANSACTIONTYPE | Used to tell Tempus what transaction type to process, which is "CCAUTH" |
| CCAUTHTYPE | Used to specify the behavior of the transaction type being performed, which is "SALE" |
| CCAMT | Used to tell Tempus what amount to process the request with |
| REPTOKEN | The tokenized payment information for capturing funds |
| TRANIDENTGUID | Used to identify the transaction by the merchant |
| TRANIDENT | Identifier number of the transaction sent from that merchant |
| ENCODING | Used to determine the character encoding of the response |

#### Request Example (JSON)

```json
{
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
```

### Request - Tempus Integration Review Notes

| Type | Date | Tempus Comment | Feedback from Integrator | Resolved |
|------|------|----------------|--------------------------|----------|
| Blocker | 01/22/2026 | When a capture request is transformed to be sent to Tempus, it now automatically sets SETINITALPAYMENT and CUSTOMERINITIATED for the request. Both are automatically set as true since the initial payment is always occurring after enrollment, and all transactions are initiated by the customer. | Resolved |
|  |  | If the CCAUTH is occurring immediately after the enrollment then the CCAUTH must include the `SETINITIALPAYMENT` tag set to true: `<SETINITIALPAYMENT>TRUE</SETINITIALPAYMENT>` | | |
|  |  | If the initial CCAUTH is not occurring immediately after the enrollment the CCAUTH integrator must include `CUSTOMERINITIATED = TRUE/FALSE` depending on whether the transaction was initiated by the customer: `<CUSTOMERINITIATED>TRUE</CUSTOMERINITIATED>` or `<CUSTOMERINITIATED>FALSE</CUSTOMERINITIATED>` | | |
|  |  | Any CCAUTH that is not the first CCAUTH with a REPTOKEN must include `CUSTOMERINITIATED = TRUE/FALSE` depending on whether the transaction was initiated by the customer. | | |

#### Integrator Comments (from PDF annotations)

- **[AM1]:** What is the context of "enrollment" here?
- **[AM2]:** Setting this to FALSE when it's not done immediately
- **[AM3]:** How can someone other than the customer initiate the payment?
- **[AM4]:** How do we know whether or not this REPTOKEN was used before?

---

### Transaction Type Specific Response Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| CCAUTHCODE | Identifier recorded to help reference a successful transaction. |
| TRANSUCCESS | Used to determine if the transaction was processed successfully. |
| TRANRESPMESSAGE | Used to record error messages from Tempus for the failed transaction. |
| SERVERDATE | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SERVERTIME | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SYSTEMTRACENUM | Used to record the system trace number coming back from Tempus for diagnostics. |
| AUTHDATE | Used to record the accounting date on which the transaction was processed successfully. |
| TRANSRESP | Response payload stored in integrating system for record keeping. |

#### Response Example (JSON)

```json
{
  "success": true,
  "response_body": {
    "TRANRESP": {
      "CCAMT": "1.99",
      "CCAVS": "12355",
      "CCEXP": "0933",
      "CCNAME": "John Doe",
      "PROFILE": "408105",
      "RECEIPT": {
        "RECEIPT1": "Auto Club Group - IFrame NPD",
        "RECEIPT2": "123 Test Ave",
        "RECEIPT3": "Auburn, IN 46706",
        "RECEIPT4": "555-555-5555",
        "RECEIPT5": "",
        "RECEIPT6": "07/17/25 04:34 PM",
        "RECEIPT7": "MID: XXXXXXXX1888",
        "RECEIPT8": "TID: XXX8667",
        "RECEIPT9": "TLI: 00000001",
        "RECEIPT10": "Card Type: VISA",
        "RECEIPT11": "Card Account: XXXXXXXXXXXX1111",
        "RECEIPT12": "Card Exp: XX/XX",
        "RECEIPT13": "Customer : 0feb4b380c954402991d846a1",
        "RECEIPT14": "Name: John Doe",
        "RECEIPT15": "Entry: Card on File",
        "RECEIPT16": "Transaction Type: AUTH",
        "RECEIPT17": "Tran Serial #: 7935720",
        "RECEIPT18": "Auth Code: OK9803",
        "RECEIPT19": "Current Authorized: $1.99",
        "RECEIPT20": "",
        "RECEIPT21": "",
        "RECEIPT22": "I agree to pay the indicated amount and",
        "RECEIPT23": "to be bound by the terms of the card",
        "RECEIPT24": "member agreement",
        "RECEIPT25": "",
        "RECEIPT26": "",
        "RECEIPT27": "________________________________________",
        "RECEIPT28": "",
        "RECEIPT29": "",
        "RECEIPT30": "",
        "RECEIPT31": "",
        "RECEIPT32": "",
        "RECEIPT33": "",
        "RECEIPTLINES": "33"
      },
      "AUTHDATE": "07/17/2025 16:34:33",
      "REPTOKEN": "36000000C25E5597ACE94A5C84598C901C69B64A",
      "RESPTYPE": "CCAUTHRESP",
      "STOREMID": "XXXXXXXX1888",
      "STORETID": "XXX8667",
      "STOREZIP": "46706",
      "CCACCOUNT": "XXXXXXXXXXXX1111",
      "CCAVSRESP": "Z",
      "CUSTIDENT": "0feb4b380c954402991d846a1",
      "ENTRYMODE": "10",
      "STORECITY": "Auburn",
      "STORENAME": "Auto Club Group - IFrame NPD",
      "CCAUTHCODE": "OK9803",
      "CCCARDTYPE": "VISA",
      "CCSALETYPE": "AUTH",
      "EMVCAPABLE": "FALSE",
      "MSRCAPABLE": "FALSE",
      "OCRCAPABLE": "FALSE",
      "PINCAPABLE": "FALSE",
      "SERVERDATE": "07/17/2025",
      "SERVERTIME": "16:34:33",
      "STOREPHONE": "555-555-5555",
      "STORESTATE": "IN",
      "AVSRESPTEXT": "Postal/ZIP matches. Street address does not match or Street address not included in request",
      "SERVICENAME": "CARD",
      "TRANSUCCESS": "TRUE",
      "CCAUTHORIZED": "FALSE",
      "CCCARDTYPEEX": "VISA",
      "CCSYSTEMCODE": "7935720",
      "ISSUERTRANID": "015198035540605",
      "RETRIEVALNUM": "000000009736",
      "SANITIZEDPAN": "4111110009001111",
      "STOREADDRESS": "123 Test Ave",
      "CAULASTACTION": "REPADDDATA",
      "CCNONAUTHRESP": "",
      "QRCODECAPABLE": "FALSE",
      "SKIPDUPECHECK": "FALSE",
      "TRANIDENTGUID": "0FEB4B38-0C95-4402-991D-846A191A89BD",
      "BARCODECAPABLE": "FALSE",
      "DEBITONLYTOKEN": "FALSE",
      "PROCESSINGCODE": "000000",
      "PROCESSORTOKEN": "1894469479681111",
      "SYSTEMTRACENUM": "010112",
      "TOKENCARDBRAND": "VISA",
      "CLESSEMVCAPABLE": "FALSE",
      "CLESSMSRCAPABLE": "FALSE",
      "REQUESTEDAMOUNT": "1.99",
      "TRANRESPMESSAGE": "OK9803",
      "TRANSARMORTOKEN": "1894469479681111",
      "AUTHORIZEDAMOUNT": "1.99",
      "MANUALKEYCAPABLE": "TRUE",
      "TERMINALLANEIDENT": "00000001",
      "AUTHORIZEDREPTOKEN": "36000000C25E5597ACE94A5C84598C901C69B64A",
      "TRANSARMORPROVIDER": "002",
      "CCAUTHRESPERRORCODE": "0",
      "TRANSARMORTOKENTYPE": "1174",
      "CCTERMINALPROMPTRESP": "",
      "REPMERCHANTTOKENIDENT": "0feb4b380c954402991d846a191a89bd20250717163326",
      "AUTHORIZEDREPMERCHANTTOKENIDENT": "0feb4b380c954402991d846a191a89bd20250717163326"
    }
  },
  "gateway_reference": "999999",
  "error_message": null,
  "auth_code": "OK705C",
  "accounting_datetime_from_pg": "05/30/2024 15:21:01"
}
```

#### Integrator Comments (from PDF annotations)

- **[SA7]:** Not sure how to approach listing this part of our response. We use certain tags from the TEMPUS response to build our response model BUT we also return the entire json response from tempus in that model as response_body. Does this mean we need to list out every tag?
- **[SA8]:** Maybe we can just include the TRANSRESP tag which is the entire response body and say that we return that back so SF can use that information to build responses.
- **[SA5]:** These come from payment proxy in the `tempus_payment_proxy_strategy` file.

### Success/Failure Determination

Responses with `TRANSUCCESS` as `TRUE` informs the system that the transaction was successful.

### Communication Error/Timeout Handling for CCAUTH

| Question | Integrator's Explanation |
|----------|--------------------------|
| How does the integrator's application handle communication errors/timeouts during the request/response? | The application does not proceed without a successful response from the gateway - the user can retry their request until it succeeds. |
| How does an integrator's application handle Tempus returned communication error codes (TRANRESPERRCODEs)? | Error codes are logged and stored in the integration system for debugging activities. |
| What is the HTTP Timeout time for this transaction type? | HTTP - 30s |

### Response - Tempus Integration Review Notes (CCAUTH)

| Type | Date | Tempus Comment | Feedback from Integrator | Resolved |
|------|------|----------------|--------------------------|----------|
| Blocker | 01/22/2025 | Timeouts on CCAUTHS should not just be retried. The transaction could have still been successful and resending the transaction could result in a duplicate transaction. | When a CCAUTH request timeouts, a maximum of three CCREVERSEs are attempted before returning a response informing the user that it has timed out. We have validated this is working using a custom service that is supposed to mock Tempus's server. Depending on the amount of the transaction, a different timeout scenario will be executed after a CCAUTH or CCREVERSE request is sent to the service. We are testing when the CCAUTH request and all subsequent CCREVERSE attempts timeout and have a separate scenario for each timeout error code. On the frontend, when a CCAUTH timeout occurs, it informs the merchant to contact Tempus support if this happens. | Resolved |

#### Tempus Guidance for CCAUTH Timeouts

> If no response from Tempus API is received within 60 seconds then the integrator should perform a reversal.
>
> If the reversal times out, it can be retried until a successful response is received.
>
> If the reversal was successful another CCAUTH can be attempted.
>
> We recommend, if these steps are completed 3 times and time outs are still occurring, the merchant should not attempt the transaction again and should contact Tempus support.

#### Integrator's Timeout Flow (from PDF annotations)

- **[AM9]:** Step 1. Attempt CCAUTH → Step 2. If timeout, CCREVERSE → Step 3. If success, CCAUTH again → Step 3b. If failure, CCREVERSE again (try 3 times) → Step 4. If success, stop. → Step 5. If failure, CCREVERSE again. (try up to 3 times, depending on # of failures from 3b.) If the total failures of CCREVERSE = 3, then we stop and report an error. Do not allow the transaction to be attempted again without re-making a new REPTOKEN.
- **[AM10]:** Possible error message in API/UI for mentioning the need to contact support.

### Transaction Type Specific Review Signoff

**Integration Review - Transaction Type:** Pending

---

## User Story #2

**High Level Description:** Back office staff may need to refund a transaction after it has been captured.

**Example Use Case:** A customer requests a refund, so the back office staff must navigate to their transaction and select the refund option. A request will be sent and the customer will receive the funds in their account if successful.

### Transaction Type #2: CCCREDIT (Refund)

**Example Use Case:** A customer requests a refund, so the back office staff must navigate to their transaction and select the refund option. A request will be sent and the customer will receive the funds in their account if successful.

**Link to Duplicate Transaction Type Documentation:** N/A

### Transaction Type Specific Request Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| RNID | Used to send transaction to the Tempus Payment Gateway |
| RNCERT | Used to secure and authenticate the connection with its API |
| TRANSACTIONTYPE | Used to tell tempus what transaction type to process |
| REPTOKEN | Used to help identify the transaction |
| CCAMT | Used to tell Tempus what amount to process the request with |
| CCLOOKUPTRANIDENTGUID | Used to help Tempus identify the previous card authorization for refunding |
| TRANIDENT | Used to identify the transaction based on the merchant's transaction identifier |
| ENCODING | Used to determine the character encoding of the response |

#### Request Example (JSON)

```json
{
  "TRANSACTION": {
    "RNID": "1234",
    "RNCERT": "12345678910",
    "TRANSACTIONTYPE": "CCCREDIT",
    "REPTOKEN": "610000003286144D98AC4C7EB0D3E4E34EA2C747",
    "CCAMT": "2.00",
    "CCLOOKUPTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
    "TRANIDENT": "0000000001",
    "ENCODING": "UTF-8"
  }
}
```

### Transaction Type Specific Response Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| TRANSUCCESS | Used to determine if the transaction was processed successfully. |
| TRANRESPMESSAGE | Used to record error messages from Tempus for the failed transaction. |
| SERVERDATE | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SERVERTIME | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SYSTEMTRACENUM | Used to record the system trace number coming back from Tempus for diagnostics. |
| AUTHDATE | Used to record the accounting date on which the transaction was processed successfully. |
| TRANSRESP | Response payload stored in integrating system for record keeping. |

#### Response Example (JSON)

```json
{
  "success": true,
  "response_body": {
    "TRANRESP": {
      "CCAMT": "21.00",
      "CCAVS": "12345",
      "CCEXP": "0528",
      "CCNAME": "John Doe",
      "PROFILE": "408105",
      "RECEIPT": {
        "RECEIPT1": "Auto Club Group - IFrame NPD",
        "RECEIPT2": "123 Test Ave",
        "RECEIPT3": "Auburn, IN 46706",
        "RECEIPT4": "555-555-5555",
        "RECEIPT5": "",
        "RECEIPT6": "08/01/25 04:03 PM",
        "RECEIPT7": "MID: XXXXXXXX1888",
        "RECEIPT8": "TID: XXX8667",
        "RECEIPT9": "TLI: 00000001",
        "RECEIPT10": "Card Type: VISA",
        "RECEIPT11": "Card Account: XXXXXXXXXXXX1111",
        "RECEIPT12": "Card Exp: XX/XX",
        "RECEIPT13": "Customer : 03819cbdd0bf41bda360ab529",
        "RECEIPT14": "Name: John Doe",
        "RECEIPT15": "Entry: Card on File",
        "RECEIPT16": "Transaction Type: SALE",
        "RECEIPT17": "Tran Serial #: 7985216",
        "RECEIPT18": "Auth Code: OK5434",
        "RECEIPT19": "Current Authorized: $21.00",
        "RECEIPT20": "",
        "RECEIPT21": "",
        "RECEIPT22": "I agree to pay the indicated amount and",
        "RECEIPT23": "to be bound by the terms of the card",
        "RECEIPT24": "member agreement",
        "RECEIPT25": "",
        "RECEIPT26": "",
        "RECEIPT27": "________________________________________",
        "RECEIPT28": "",
        "RECEIPT29": "",
        "RECEIPT30": "",
        "RECEIPT31": "",
        "RECEIPT32": "",
        "RECEIPT33": "",
        "RECEIPTLINES": "33"
      },
      "AUTHDATE": "08/01/2025 16:03:38",
      "REPTOKEN": "13000000A72557E6C1C14331826DD0DC58426E79",
      "RESPTYPE": "CCAUTHRESP",
      "STOREMID": "XXXXXXXX1888",
      "STORETID": "XXX8667",
      "STOREZIP": "46706",
      "CCACCOUNT": "XXXXXXXXXXXX1111",
      "CCAVSRESP": "Z",
      "CUSTIDENT": "03819cbdd0bf41bda360ab529",
      "ENTRYMODE": "10",
      "STORECITY": "Auburn",
      "STORENAME": "Auto Club Group - IFrame NPD",
      "CCAUTHCODE": "OK5434",
      "CCCARDTYPE": "VISA",
      "CCSALETYPE": "SALE",
      "EMVCAPABLE": "FALSE",
      "MSRCAPABLE": "FALSE",
      "OCRCAPABLE": "FALSE",
      "PINCAPABLE": "FALSE",
      "SERVERDATE": "08/01/2025",
      "SERVERTIME": "16:03:39",
      "STOREPHONE": "555-555-5555",
      "STORESTATE": "IN",
      "AVSRESPTEXT": "Postal/ZIP matches. Street address does not match or Street address not included in request",
      "SERVICENAME": "CARD",
      "TRANSUCCESS": "TRUE",
      "CCAUTHORIZED": "TRUE",
      "CCCARDTYPEEX": "VISA",
      "CCSYSTEMCODE": "7985216",
      "ISSUERTRANID": "015213954267536",
      "RETRIEVALNUM": "000000010595",
      "SANITIZEDPAN": "4111110009001111",
      "STOREADDRESS": "123 Test Ave",
      "CAULASTACTION": "REPADDDATA",
      "CCNONAUTHRESP": "",
      "QRCODECAPABLE": "FALSE",
      "SKIPDUPECHECK": "FALSE",
      "TRANIDENTGUID": "03819CBD-D0BF-41BD-A360-AB52988D4830",
      "BARCODECAPABLE": "FALSE",
      "DEBITONLYTOKEN": "FALSE",
      "PROCESSINGCODE": "000000",
      "PROCESSORTOKEN": "1894469479681111",
      "SYSTEMTRACENUM": "010980",
      "TOKENCARDBRAND": "VISA",
      "CLESSEMVCAPABLE": "FALSE",
      "CLESSMSRCAPABLE": "FALSE",
      "REQUESTEDAMOUNT": "21.00",
      "TRANRESPMESSAGE": "OK5434",
      "TRANSARMORTOKEN": "1894469479681111",
      "AUTHORIZEDAMOUNT": "21.00",
      "MANUALKEYCAPABLE": "TRUE",
      "TERMINALLANEIDENT": "00000001",
      "AUTHORIZEDREPTOKEN": "13000000A72557E6C1C14331826DD0DC58426E79",
      "TRANSARMORPROVIDER": "002",
      "CCAUTHRESPERRORCODE": "0",
      "TRANSARMORTOKENTYPE": "1174",
      "CCTERMINALPROMPTRESP": "",
      "REPMERCHANTTOKENIDENT": "03819cbdd0bf41bda360ab52988d483020250801160318",
      "AUTHORIZEDREPMERCHANTTOKENIDENT": "03819cbdd0bf41bda360ab52988d483020250801160318"
    }
  },
  "gateway_reference": "999999",
  "error_message": null,
  "auth_code": "OK256C",
  "accounting_datetime_from_pg": "05/06/2024 14:33:07"
}
```

### Success/Failure Determination

Responses with `TRANSUCCESS` as `TRUE` informs the system that the transaction was successful.

### Communication Error/Timeout Handling for CCCREDIT

| Question | Integrator's Explanation |
|----------|--------------------------|
| How does the integrator's application handle communication errors/timeouts during the request/response? | The application does not proceed without a successful response from the gateway - the user can retry their request until it succeeds. |
| How does an integrator's application handle Tempus returned communication error codes (TRANRESPERRCODEs)? | Error codes are logged and stored in the integration system for debugging activities. |
| What is the HTTP Timeout time for this transaction type? | HTTP - 30s |

### Response - Tempus Integration Review Notes (CCCREDIT)

| Type | Date | Tempus Comment | Feedback from Integrator | Resolved |
|------|------|----------------|--------------------------|----------|
| Blocker | 01/22/2026 | Similar guidance here as CCAUTH. Timeouts on CCCREDITs should not just be retried. The transaction could have still been successful and resending the transaction could result in a duplicate transaction. | When a CCCREDIT request timeouts, a maximum of three CCREVERSEs are attempted before returning a response informing the user that it has timed out. We have validated this is working using a custom service that is supposed to mock Tempus's server. Depending on the amount refunded, a different timeout scenario will be executed after a CCCREDIT or CCREVERSE request is sent to the service. We are testing when the CCCREDIT request and all subsequent CCREVERSE attempts timeout and have a separate scenario for each timeout error code. On the frontend, when a CCCREDIT timeout occurs while trying to refund a transaction, it informs the merchant to contact Tempus support if this happens. | Resolved |

#### Tempus Guidance for CCCREDIT Timeouts

> Similar guidance as CCAUTH.
>
> If no response from Tempus API is received within 60 seconds then the integrator should perform a reversal.
>
> If the reversal times out, it can be retried until a successful response is received.
>
> If the reversal was successful another CCCREDIT can be attempted.
>
> We recommend, if these steps are completed 3 times and time outs are still occurring, the merchant should not attempt the transaction again and should contact Tempus support.

#### Integrator Comments (from PDF annotations)

- **[AM15]:** How do we recognize that the reversal was attempted 3 times?
- **[AM16]:** How should we notify the user that support (Tempus) needs to be contacted?

### Transaction Type Specific Review Signoff

**Integration Review - Transaction Type:** Pending

---

## User Story #3

**High Level Description:** Back office staff may need a transaction to be canceled before or not long after it's been captured.

**Example Use Case:** A customer suddenly doesn't need the service or items in the transaction before confirming the purchase. The back office staff must navigate to the transaction and select the void option. A request will be sent and the transaction will be canceled if successful.

### Transaction Type #3: CCREVERSE (Void)

**Example Use Case:** A customer suddenly doesn't need the service or items in the transaction before confirming the purchase. The back office staff must navigate to the transaction and select the void option. A request will be sent and the transaction will be canceled if successful.

**Link to Duplicate Transaction Type Documentation:** N/A

### Transaction Type Specific Request Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| RNID | Used to send transaction to the Tempus Payment Gateway |
| RNCERT | Used to secure and authenticate the connection with its API |
| TRANSACTIONTYPE | Used to tell Tempus what transaction type to process, which is "CCAUTH" |
| CCTRANIDENTGUID | Used to identify the transaction by the merchant |
| TRANIDENT | Used to check if the amount was collected with the transaction record |
| CCREVERSEAMT | Used to tell Tempus what amount to process the request with |
| ENCODING | Used to determine the character encoding of the response |

#### Request Example (JSON)

```json
{
  "TRANSACTION": {
    "RNID": "1234",
    "RNCERT": "12345678910",
    "TRANSACTIONTYPE": "CCREVERSE",
    "CCTRANIDENTGUID": "9f98d3f6-8dca-40e6-8115-79ef204f6edd",
    "TRANIDENT": "0000000001",
    "CCREVERSEAMT": "2.00",
    "ENCODING": "UTF-8"
  }
}
```

### Transaction Type Specific Response Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| CCAUTHCODE | Identifier recorded to help reference a successful transaction. |
| TRANSUCCESS | Used to determine if the transaction was processed successfully. |
| TRANRESPMESSAGE | Used to record error messages from Tempus for the failed transaction. Optional field that is only used when transactions are completed unsuccessfully. |
| SERVERDATE | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SERVERTIME | Used to calculate the accounting date on which the transaction was processed unsuccessfully. |
| SYSTEMTRACENUM | Used to record the system trace number coming back from Tempus for diagnostics. |
| AUTHDATE | Used to record the accounting date on which the transaction was processed successfully. |
| TRANSRESP | Response payload stored in integrating system for record keeping. |

#### Response Example (JSON)

```json
{
  "success": true,
  "response_body": {
    "TRANRESP": {
      "CCAMT": "0.00",
      "CCAVS": "12345",
      "CCEXP": "0330",
      "CCNAME": "John Doe",
      "PROFILE": "408105",
      "RECEIPT": {
        "RECEIPT1": "Auto Club Group - IFrame NPD",
        "RECEIPT2": "123 Test Ave",
        "RECEIPT3": "Auburn, IN 46706",
        "RECEIPT4": "555-555-5555",
        "RECEIPT5": "",
        "RECEIPT6": "08/01/25 04:02 PM",
        "RECEIPT7": "MID: XXXXXXXX1888",
        "RECEIPT8": "TID: XXX8667",
        "RECEIPT9": "TLI: 00000001",
        "RECEIPT10": "Card Type: VISA",
        "RECEIPT11": "Card Account: XXXXXXXXXXXX1111",
        "RECEIPT12": "Card Exp: XX/XX",
        "RECEIPT13": "Customer : 05db66a4f5ba4d8d82115ac1d",
        "RECEIPT14": "Name: John Doe",
        "RECEIPT15": "Entry: Card on File",
        "RECEIPT16": "Transaction Type: SALE",
        "RECEIPT17": "Tran Serial #: 7985214",
        "RECEIPT18": "Auth Code: OK5214",
        "RECEIPT19": "Total Authorized: $21.00",
        "RECEIPT20": "Total Reversed: $21.00",
        "RECEIPT21": "Current Authorized: $0.00",
        "RECEIPT22": "",
        "RECEIPT23": "",
        "RECEIPT24": "*** NO SIGNATURE REQUIRED ***",
        "RECEIPT25": "",
        "RECEIPT26": "",
        "RECEIPT27": "",
        "RECEIPT28": "",
        "RECEIPT29": "",
        "RECEIPTLINES": "29"
      },
      "AUTHDATE": "08/01/2025 16:02:22",
      "REPTOKEN": "D70000008B862A75B0F84DE9B4EB5540C3CC34A5",
      "RESPTYPE": "CCREVERSERESP",
      "STOREMID": "XXXXXXXX1888",
      "STORETID": "XXX8667",
      "STOREZIP": "46706",
      "CCACCOUNT": "XXXXXXXXXXXX1111",
      "CCAVSRESP": "Z",
      "CUSTIDENT": "05db66a4f5ba4d8d82115ac1d",
      "ENTRYMODE": "10",
      "STORECITY": "Auburn",
      "STORENAME": "Auto Club Group - IFrame NPD",
      "CCAUTHCODE": "OK5214",
      "CCCARDTYPE": "VISA",
      "CCSALETYPE": "SALE",
      "EMVCAPABLE": "FALSE",
      "MSRCAPABLE": "FALSE",
      "OCRCAPABLE": "FALSE",
      "PINCAPABLE": "FALSE",
      "SERVERDATE": "08/01/2025",
      "SERVERTIME": "16:02:48",
      "STOREPHONE": "555-555-5555",
      "STORESTATE": "IN",
      "AVSRESPTEXT": "Postal/ZIP matches. Street address does not match or Street address not included in request",
      "SERVICENAME": "CARD",
      "TRANSUCCESS": "TRUE",
      "CCAUTHORIZED": "FALSE",
      "CCCARDTYPEEX": "VISA",
      "CCREVERSEAMT": "21.00",
      "CCSYSTEMCODE": "7985214",
      "ISSUERTRANID": "015213433738007",
      "RETRIEVALNUM": "000000010593",
      "SANITIZEDPAN": "4111110009001111",
      "STOREADDRESS": "123 Test Ave",
      "CCNONAUTHRESP": "",
      "CCREVERSEDATE": "08/01/2025 16:02:48",
      "QRCODECAPABLE": "FALSE",
      "SKIPDUPECHECK": "FALSE",
      "TRANIDENTGUID": "05DB66A4-F5BA-4D8D-8211-5AC1D4214639",
      "BARCODECAPABLE": "FALSE",
      "DEBITONLYTOKEN": "FALSE",
      "PROCESSINGCODE": "000000",
      "PROCESSORTOKEN": "1894469479681111",
      "SYSTEMTRACENUM": "010978",
      "TOKENCARDBRAND": "VISA",
      "CLESSEMVCAPABLE": "FALSE",
      "CLESSMSRCAPABLE": "FALSE",
      "REQUESTEDAMOUNT": "21.00",
      "TRANRESPMESSAGE": "REVERSE COMPLETE",
      "TRANSARMORTOKEN": "1894469479681111",
      "AUTHORIZEDAMOUNT": "0.00",
      "MANUALKEYCAPABLE": "TRUE",
      "TERMINALLANEIDENT": "00000001",
      "AUTHORIZEDREPTOKEN": "D70000008B862A75B0F84DE9B4EB5540C3CC34A5",
      "TRANSARMORPROVIDER": "002",
      "CCAUTHRESPERRORCODE": "0",
      "CCREVERSEREQUESTAMT": "21.00",
      "TRANSARMORTOKENTYPE": "1174",
      "CCTERMINALPROMPTRESP": "",
      "REPMERCHANTTOKENIDENT": "05db66a4f5ba4d8d82115ac1d421463920250801160152",
      "AUTHORIZEDREPMERCHANTTOKENIDENT": "05db66a4f5ba4d8d82115ac1d421463920250801160152"
    }
  },
  "gateway_reference": "999999",
  "error_message": null,
  "auth_code": "OK483C",
  "accounting_datetime_from_pg": "05/17/2024 09:33:38"
}
```

### Success/Failure Determination

Responses with `TRANSUCCESS` as `TRUE` informs the system that the transaction was successful.

### Communication Error/Timeout Handling for CCREVERSE

| Question | Integrator's Explanation |
|----------|--------------------------|
| How does the integrator's application handle communication errors/timeouts during the request/response? | The application does not proceed without a successful response from the gateway - the user can retry their request until it succeeds. |
| How does an integrator's application handle Tempus returned communication error codes (TRANRESPERRCODEs)? | Error codes are logged and stored in the integration system for debugging activities. |
| What is the HTTP Timeout time for this transaction type? | HTTP - 30s |

### Transaction Type Specific Review Signoff

**Integration Review - Transaction Type:** Pending

---

## User Story #4

**High Level Description:** Customers need to provide their credit card details to the merchant to be sent to Tempus.

**Example Use Case:** Merchant requests payment for goods or services from the customer; customer chooses to use their credit card to pay.

### Transaction Type #4: PPREQUESTPAYMENT

**Example Use Case:** Customer is given a summary of the goods/services they are paying for before proceeding to payment details. When directed to the payment details screen, they are then presented with a form to enter credit card details.

**Link to Duplicate Transaction Type Documentation:** N/A

### Transaction Type Specific Request Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| RNID | Used to send transaction to the Tempus Payment Gateway |
| RNCERT | Used to secure and authenticate the connection with its API |
| TXNAUTH | Authentication code for the API to recognize that the integrator is allowed to make requests |
| REFERURL | (Unused) Callback URL for the iFrame after the details are posted. This is no longer used due to the change to the iFrame PostMessage API implementation. |
| AUTHENTICATETILL | Timeframe of when the iFrame token session should expire, in milliseconds. |
| REPMERCHANTTOKENIDENT | Unique ID for generating the Tempus Tokenizer iFrame Session |
| DATE | Date string of the current date the request is being made |

#### Request Example (JSON)

```json
{
  "TRANSACTION": {
    "RNID": "123456",
    "RNCERT": "<RNCERT>",
    "TRANSACTIONTYPE": "PPREQUESTPAYMENT",
    "TXNAUTH": "8E8FEA9BDE29F79AA256799018F1EA66A3F8843B6E1C878A291B151E6FFD64A1",
    "AUTHENTICATETILL": "2026-11-20T14:18:34.550-05:00Z",
    "REPMERCHANTTOKENIDENT": "e942d2ae04e8438189b48c4614d8ba9520251120141834",
    "DATE": "20251120"
  }
}
```

### Transaction Type Specific Response Evaluation

| Tempus Tag Name | Description/Note of Why this Tag is Used |
|-----------------|------------------------------------------|
| RESPTYPE | Code to help us ensure this response type is for starting a Tempus Tokenizer iFrame session |
| SESSIONID | Actual Session ID to pass to the iFrame URL for the customer to use |
| PROFILE | Matches RNID of the initial request |
| SERVERDATE | Used to calculate the date on which the request was processed successfully. |
| SERVERTIME | Used to calculate the time on which the transaction was processed successfully. |
| SYSTEMTRACENUM | Used to record the system trace number coming back from Tempus for diagnostics. |
| TRANSUCCESS | Ensures the request itself was successful |
| TRANSRESP | Response payload stored in integrating system for record keeping. |

#### Response Example (JSON)

```json
{
  "TRANRESP": {
    "RESPTYPE": "PPREQUESTPAYMENTRESP",
    "SESSIONID": "68332BB2-1F5E-42AC-BD82-30C68022AB51",
    "SERVERDATE": "06/10/2025",
    "SERVERTIME": "10:58:22",
    "TRANRESPMESSAGE": "",
    "PROFILE": "408105",
    "TRANSUCCESS": "TRUE"
  }
}
```

### Success/Failure Determination

Responses with `TRANSUCCESS` as `TRUE` informs the system that the session was generated successfully. Additionally, a non-null `SESSIONID` value helps us determine success.

### Communication Error/Timeout Handling for PPREQUESTPAYMENT

| Question | Integrator's Explanation |
|----------|--------------------------|
| How does the integrator's application handle communication errors/timeouts during the request/response? | The application does not proceed without a successful response from the gateway - the user can retry their request until it succeeds. |
| How does an integrator's application handle Tempus returned communication error codes (TRANRESPERRCODEs)? | Error codes are logged and stored in the integration system for debugging activities. |
| What is the HTTP Timeout time for this transaction type? | HTTP - 30s |

### Transaction Type Specific Review Signoff

**Integration Review - Transaction Type:** Pending
