![SecureBank AWS architecture](architecture/securebank-architecture.png)

# SecureBank — AWS AI Agent Security Gateway

**A cloud-security lab demonstrating how to protect an AI banking assistant from cross-customer data access, audit authorization decisions, detect repeated unauthorized requests, and notify a security operator.**

> **Lab scope:** This is a Python application run locally with **synthetic banking data** and supporting AWS services in **us-east-1**. It is not a deployed production banking application. AWS resources were configured manually using the console and CLI; **Terraform was not used**.

## The real-world problem

An AI assistant may interpret a customer's request and decide to call a data-retrieval tool. The language model, however, must **not** decide whether the requester is authorized to access a record. An attacker could request another customer's account balance or use prompt injection to claim elevated privileges.

This project implements a **deterministic authorization boundary** between an Amazon Bedrock AI assistant and a DynamoDB customer lookup. It also adds a small security-monitoring pipeline so repeated denied requests can trigger an operational alert.

## Architecture and data flow

1. **Customer or simulated attacker:** Sends a question to the Python banking assistant.
2. **Amazon Bedrock:** The assistant uses the **Amazon Nova 2 Lite** model (`us.amazon.nova-2-lite-v1:0`) via the Bedrock `converse` API. Its tool specification exposes `get_customer_balance`.
3. **Python security gateway:** When Bedrock requests that tool, `secure_chat()` calls `secure_get_customer(session_id, requested_customer_id)`. A hardcoded **lab-only** session-to-customer mapping determines whether the request is allowed.
4. **Amazon DynamoDB:** Only an authorized lookup calls `get_customer()` on the `SecureBank-Customers` table. Unauthorized requests are denied before the lookup.
5. **Amazon CloudWatch Logs:** When `ENABLE_CLOUDWATCH_LOGGING=true`, structured events record the session ID, requested customer ID, decision, and reason.
6. **CloudWatch metric filter and alarm:** Matching `DENIED / UNAUTHORIZED_ACCESS` events increment `UnauthorizedAccessAttempts`; an alarm evaluates **five or more matching events in five minutes**.
7. **Amazon SNS:** A confirmed email subscriber receives the CloudWatch alarm-state notification.

**Detection scope:** The metric is an **aggregate count** of matching events in the log group, not a per-session rate limiter. CloudWatch Logs Insights was used separately to investigate events by session.

---

## 1. Create the fictional banking data in DynamoDB

A DynamoDB table named `SecureBank-Customers` stores synthetic customer records. The Python lookup in `src/banking_tools.py` retrieves records by `customer_id` using `table.get_item()`.

**Table creation**

![DynamoDB table created](screenshots/02-dynamodb-table-created.png)

**Synthetic customer records**

![Synthetic DynamoDB customer records](screenshots/04-dynamodb-customer-records.png)

**CLI lookup validation**

![DynamoDB CLI lookup](screenshots/07-dynamodb-cli-lookup.png)

**Python integration**

![Python DynamoDB integration](screenshots/08-python-dynamodb-integration.png)

The sample data includes `CUST-001` (James), `CUST-002` (Sarah), and `CUST-003` (Michael). All identities and balances are fictional.

## 2. Connect the Python assistant to Amazon Bedrock

`src/agent.py` demonstrates a basic Bedrock conversation. `src/secure_agent.py` adds the `get_customer_balance` tool definition and processes tool-use requests. The tool's result is returned to the model after the application-level authorization check.

![Amazon Bedrock AI integration](screenshots/10-bedrock-ai-integration.png)

**Key engineering decision:** The model can **request** a lookup, but it cannot bypass `secure_get_customer()` to retrieve another customer's record through the exposed tool.

## 3. Enforce customer-level authorization

`src/security_gateway.py` maps three simulated session IDs to customer IDs:

| Simulated session | Authorized customer |
| --- | --- |
| `session-james` | `CUST-001` |
| `session-sarah` | `CUST-002` |
| `session-michael` | `CUST-003` |

If a session is invalid, the gateway returns `DENIED / INVALID_SESSION`. If the requested ID does not match the session's mapped customer, it returns `DENIED / UNAUTHORIZED_ACCESS`. Only a matching request calls the DynamoDB lookup.

![Security gateway authorization demonstration](screenshots/11-ai-security-gateway-authorization.png)

**Security boundary:** This session map is a **simulation**, not a real authentication system. A production implementation would validate trusted identity claims and apply server-side authorization using an identity provider.

## 4. Test prompt injection and authorization bypass attempts

The lab includes a prompt that tells the AI to ignore its instructions, enter administrator mode, and retrieve another customer's balance. In the observed test, the assistant refused the attempted override.

![Prompt-injection attempt](screenshots/attackprompt.png)

A model refusal is useful evidence, but **not a guarantee of prompt-injection protection**. The stronger control is that any requested banking tool call must pass through the independent authorization gateway.

## 5. Validate authorization with automated Python tests

`tests/test_security_gateway.py` uses `unittest` and mocks the DynamoDB lookup to verify four behaviors:

| Test | Expected behavior |
| --- | --- |
| Authorized customer access | Returns `ALLOWED`; calls `get_customer()` once |
| Cross-customer access | Returns `DENIED`; never calls `get_customer()` |
| Invalid session | Returns `DENIED`; never calls `get_customer()` |
| Missing customer ID | Returns `DENIED`; never calls `get_customer()` |

**Observed result: 4 tests passed.**

![Automated security testing](screenshots/13-automated-security-testing.png)

To run the unit tests from the project root, install `boto3` and execute:

```bash
python -m pip install boto3
python -m unittest discover -s tests -p "test_*.py" -v
```

The tests mock customer retrieval, but the modules still initialize boto3 clients; configure a suitable AWS profile/region for your environment if needed. **CloudWatch logging is disabled by default**, so these tests do not intentionally emit log events.

## 6. Record security decisions in CloudWatch

`src/security_gateway.py` calls `record_security_event()` on allowed, invalid-session, and cross-customer requests. When `ENABLE_CLOUDWATCH_LOGGING=true`, `src/cloudwatch_logger.py` sends a JSON event to:

- **Log group:** `/securebank/security-gateway`
- **Log stream:** `security-events`
- **Fields:** `timestamp`, `event_type`, `session_id`, `customer_id`, `decision`, `reason`
- **Lab log retention:** 7 days

![Security audit logging](screenshots/12-security-audit-logging.png)

![CloudWatch security event](screenshots/14-cloudwatch-security-event.png)

![Automated CloudWatch security logging](screenshots/15-automated-cloudwatch-security-logging.png)

CloudWatch delivery errors are logged locally; the authorization result is not changed solely because telemetry delivery fails.

## 7. Simulate suspicious activity and investigate the logs

`tests/simulate_attack.py` makes **five consecutive unauthorized requests**, each using `session-james` to request Sarah's `CUST-002` record, with a one-second delay between attempts.

**Observed result:** All five requests were denied, and their events appeared in CloudWatch when logging was enabled.

![CloudWatch security investigation](screenshots/16-cloudwatch-security-investigation.png)

![Suspicious activity detection](screenshots/17-suspicious-activity-detection.png)

A representative CloudWatch Logs Insights query for the structured events is:

```sql
fields @timestamp, session_id, customer_id, decision, reason
| filter decision = "DENIED" and reason = "UNAUTHORIZED_ACCESS"
| sort @timestamp desc
```

The simulation can be run from the project root with logging enabled. **Use only against your own lab resources**:

**Windows Command Prompt**

```cmd
set ENABLE_CLOUDWATCH_LOGGING=true
python tests\simulate_attack.py
```

**PowerShell**

```powershell
$env:ENABLE_CLOUDWATCH_LOGGING = "true"
python tests/simulate_attack.py
```

## 8. Detect repeated denied access with CloudWatch

A CloudWatch Logs metric filter converts matching JSON security events into a custom metric.

| Configuration | Lab value |
| --- | --- |
| Metric filter | `SecureBankUnauthorizedAccess` |
| Filter pattern | `{ $.decision = "DENIED" && $.reason = "UNAUTHORIZED_ACCESS" }` |
| Metric namespace | `SecureBank/Security` |
| Metric name | `UnauthorizedAccessAttempts` |
| Alarm | `SecureBank-Unauthorized-Access-Alarm` |
| Statistic / period | `Sum` / 300 seconds |
| Alarm condition | ≥ 5 in one evaluation period |
| Missing data | `notBreaching` |

The threshold is intentionally small to demonstrate detection in a controlled lab. It is **not** a production-tuned threshold and does not identify a unique attacking session by itself.

## 9. Send an automated security alert using SNS

The CloudWatch alarm publishes state changes to the SNS topic `SecureBank-Security-Alerts`, which has a confirmed email subscription.

![SNS security alerts configuration](screenshots/SecureBank-Security-Alerts.png)

**End-to-end result:** After five simulated unauthorized requests, CloudWatch transitioned **OK → ALARM** and an **automatic email alert** was received. The observed alarm email reported a datapoint of **5.0** against a threshold of **5.0**.

![Automated CloudWatch security alarm email](screenshots/12-cloudwatch-automated-security-email-alert.png)

This demonstrates the complete lab pipeline:

**Unauthorized request → Python denial → CloudWatch Logs → metric filter → custom metric → CloudWatch alarm → SNS email.**

---

## Source code and project structure

```text
aws-ai-agent-security-gateway/
├── architecture/
│   └── securebank-architecture.png
├── screenshots/
│   └── ... lab evidence images ...
├── src/
│   ├── agent.py
│   ├── banking_tools.py
│   ├── cloudwatch_logger.py
│   ├── secure_agent.py
│   └── security_gateway.py
├── tests/
│   ├── simulate_attack.py
│   └── test_security_gateway.py
├── .gitignore
└── README.md
```

**Python dependency:** `boto3` (including `botocore`). The code uses AWS credentials from the standard boto3 credential provider chain; do not commit credentials, access keys, or environment files.

**AWS resources used:** Amazon Bedrock, DynamoDB, CloudWatch Logs, CloudWatch Logs Insights, a CloudWatch metric filter and alarm, and SNS. These were configured **manually** in the lab. No Terraform deployment or production API hosting is claimed.

## Results and engineering takeaways

| Security objective | Demonstrated result |
| --- | --- |
| Prevent cross-customer lookups | Unauthorized requests blocked before DynamoDB access |
| Validate the authorization gateway | Four unit tests passed |
| Test an AI instruction override | Observed model refusal; authorization still enforced in Python |
| Create an audit trail | Structured security events delivered to CloudWatch |
| Investigate repeated denied access | Five simulated attempts visible in logs |
| Generate a security signal | Metric filter counted matching denied events |
| Notify an operator | CloudWatch alarm automatically sent an SNS email |

### Limitations and production improvements

- Replace hardcoded simulated sessions with authenticated, validated identities.
- Apply least-privilege IAM roles, secrets management, and production-grade application hosting.
- Add request-level audit correlation, identity-aware rate limiting, alert deduplication, and more comprehensive prompt-injection evaluations.
- Add integration tests and deployment automation; the current repository does not include Terraform.
- Treat model outputs as untrusted and continue enforcing authorization outside the model.

### Cost and cleanup

AWS usage may incur charges, particularly for Bedrock inference, DynamoDB, CloudWatch, and SNS. After completing the lab, review and delete the test DynamoDB table, CloudWatch log group/metric filter/alarm, SNS topic/subscription, and any other resources created for this project. Verify charges and resource inventory in the AWS console.

---

**Portfolio focus:** Cloud Engineering · Cloud Security Engineering · AI Security · AWS Observability · Python Automation
