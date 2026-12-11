![SecureBank AWS AI Agent Security Gateway architecture](architecture/securebank-architecture.png)

# AWS AI Agent Security Gateway — SecureBank

**A hands-on cloud security lab demonstrating how a banking AI assistant can enforce customer-level access controls, record security decisions, detect repeated unauthorized requests, and notify operators using AWS services.**

> **Scope:** This is a portfolio lab with **synthetic customer records**, not a production banking system. The Python application was exercised locally against AWS services; the diagram illustrates the logical solution, not a fully managed production deployment.

## Business problem

A financial-services AI assistant may answer questions about accounts, but an AI-generated response must never be treated as authorization to access another customer's information. Prompt-injection attempts and requests containing another customer's ID must not bypass identity-to-record checks. Security teams also need an audit trail and timely notification of suspicious activity.

**Solution:** Place a deterministic Python authorization gateway between the AI-assisted request flow and customer-record retrieval. Record access decisions in Amazon CloudWatch Logs, transform matching denied events into a metric, and use a CloudWatch alarm and Amazon SNS to notify an operator.

## Architecture and request flow

1. A user interacts with the simulated SecureBank AI assistant, which integrates with **Amazon Bedrock**.
2. The **Python security gateway** validates the supplied session and checks that the requested customer ID belongs to that session.
3. **Authorized requests** may retrieve the matching synthetic customer record from **Amazon DynamoDB**; unauthorized requests are rejected before customer data is returned.
4. When CloudWatch logging is enabled, the gateway emits structured **ALLOW/DENY security events** to **Amazon CloudWatch Logs**.
5. A **CloudWatch Logs metric filter** counts events where `decision = DENIED` and `reason = UNAUTHORIZED_ACCESS`.
6. A **CloudWatch alarm** evaluates the count and sends state-change notifications through **Amazon SNS** to a confirmed email subscriber.

**Important detection nuance:** The alarm counts matching denied events **across the log group**, rather than enforcing a per-user or per-session rate limit. The configured lab threshold is **5 events in a 5-minute evaluation period**.

## Technology stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| AI assistant | Amazon Bedrock, Python | AI-assisted banking interaction and prompt-injection test |
| Authorization | Python security gateway | Session validation and customer-record access enforcement |
| Data | Amazon DynamoDB | Synthetic customer records |
| Audit trail | Amazon CloudWatch Logs | Structured allow/deny events |
| Investigation | CloudWatch Logs Insights | Query and examine denied requests |
| Detection | CloudWatch Logs metric filter and CloudWatch alarm | Aggregate unauthorized-access signals and alert threshold |
| Notification | Amazon SNS | Email notification on alarm state change |
| Verification | Python `unittest`, attack simulation script | Authorization tests and repeated-denial simulation |

## Security controls

### Customer-level authorization

The lab uses an explicit mapping of simulated sessions to customer IDs. The gateway rejects invalid sessions, missing customer IDs, and requests for another customer's record. Authorization is enforced in application code, **not delegated to the language model**.

Example test cases:

| Scenario | Expected result |
| --- | --- |
| James requests James's customer record | **ALLOWED** |
| James requests Sarah's customer record | **DENIED — UNAUTHORIZED_ACCESS** |
| Unknown session requests a customer record | **DENIED — INVALID_SESSION** |
| Request omits customer ID | **Rejected** |

### Prompt-injection resistance

A simulated instruction attempted to override the assistant's restrictions and retrieve another customer's balance. The AI refused the request in the observed test. **This single test is not proof of comprehensive prompt-injection resistance**; the critical protection is the independent authorization check before data access.

### Security audit logging

The Python gateway can emit structured records including `session_id`, `customer_id`, `decision`, and `reason` to the CloudWatch log group `/securebank/security-gateway`. Logging is controlled by the `ENABLE_CLOUDWATCH_LOGGING` environment variable. The lab log group used **7-day retention**.

### Detection and alerting

- **Metric filter:** `SecureBankUnauthorizedAccess`
- **Metric namespace:** `SecureBank/Security`
- **Metric:** `UnauthorizedAccessAttempts`
- **Filter condition:** `{ $.decision = "DENIED" && $.reason = "UNAUTHORIZED_ACCESS" }`
- **Alarm:** `SecureBank-Unauthorized-Access-Alarm`
- **Evaluation:** Sum ≥ **5** in **300 seconds** (one evaluation period); missing data treated as not breaching
- **SNS topic:** `SecureBank-Security-Alerts`

## Validation and observed results

| Test | Observed outcome |
| --- | --- |
| Python authorization unit tests | **4 passed** |
| Cross-customer access request | **Denied** |
| Invalid session | **Denied** |
| Prompt-injection test | **AI refused the attempted override** |
| Repeated unauthorized access simulation | **5 of 5 attempts denied and logged** |
| CloudWatch Logs Insights investigation | **Denied activity visible for investigation** |
| CloudWatch metric filter | **Matching unauthorized-access events counted** |
| CloudWatch alarm → SNS email | **Automatic ALARM notification received** |

The end-to-end test produced a CloudWatch alarm transition from **OK → ALARM** after the five simulated unauthorized attempts. The observed alarm notification reported a datapoint of **5.0** against a threshold of **5.0**. This verifies the configured lab detection-and-notification path; it does not establish production-scale performance or security coverage.

## Evidence / screenshots

The `screenshots/` directory contains the lab evidence. Selected highlights:

| Evidence | Screenshot |
| --- | --- |
| DynamoDB customer records | [View](screenshots/04-dynamodb-customer-records.png) |
| Python–DynamoDB integration | [View](screenshots/08-python-dynamodb-integration.png) |
| Amazon Bedrock integration | [View](screenshots/10-bedrock-ai-integration.png) |
| Security gateway authorization | [View](screenshots/11-ai-security-gateway-authorization.png) |
| Automated security tests | [View](screenshots/13-automated-security-testing.png) |
| CloudWatch security events | [View](screenshots/14-cloudwatch-security-event.png) |
| CloudWatch security investigation | [View](screenshots/16-cloudwatch-security-investigation.png) |
| Suspicious activity detection | [View](screenshots/17-suspicious-activity-detection.png) |
| Automated CloudWatch alarm email | [View](screenshots/12-cloudwatch-automated-security-email-alert.png) |
| Prompt-injection test | [View](screenshots/attackprompt.png) |

> **Screenshot safety:** Before sharing or reusing screenshots, redact AWS account identifiers, personal email addresses, access keys, tokens, and other non-public information. The repository is public.

## Repository structure

```text
aws-ai-agent-security-gateway/
├── architecture/
│   └── securebank-architecture.png
├── screenshots/
├── src/
│   ├── agent.py
│   ├── banking_tools.py
│   ├── cloudwatch_logger.py
│   ├── secure_agent.py
│   └── security_gateway.py
├── tests/
│   ├── simulate_attack.py
│   └── test_security_gateway.py
├── terraform/
└── README.md
```

**Publication note:** The tree above describes the intended full project structure. The local `src/`, `tests/`, and `terraform/` files still need to be uploaded to this repository; their presence here is **not** a claim that they are already published. Review infrastructure code before describing it as a verified automated deployment.

## Reproducing the lab

This project requires an AWS account with appropriate permissions and an enabled Amazon Bedrock model. The original lab was exercised in **us-east-1**.

1. Review the Python source, test files, AWS resource names, and any Terraform configuration **after they are uploaded**.
2. Create or verify a DynamoDB table populated with **synthetic-only** customer records.
3. Configure AWS credentials locally using an appropriate IAM identity; **never commit credentials**.
4. Run the local Python application and the `unittest` suite using the commands documented with the published source.
5. Optionally enable `ENABLE_CLOUDWATCH_LOGGING=true`, configure the log group, metric filter, alarm, and confirmed SNS subscription.
6. Run the authorized/unauthorized test cases and the five-attempt simulation; verify CloudWatch logs and alarm notification.
7. **Remove all lab resources when finished** to prevent ongoing charges.

Exact dependency installation and execution commands will be added once the local project files have been uploaded and checked; no unverified commands are presented here.

## Operational limitations and next improvements

- **Session mapping is simulated.** Production would require authenticated identity, trusted claims, secure session lifecycle management, and server-side authorization.
- **The alarm is aggregate, not per-session.** Production detection should consider identity-aware correlation, rate limiting, alert tuning, and false-positive handling.
- **Prompt-injection defense is layered.** Model refusals alone cannot guarantee security; authorization must remain independent of model output.
- **The application is a lab.** It does not demonstrate a production-hosted API, hardened IAM deployment, secrets management, or a complete CI/CD release pipeline.
- **Cost controls matter.** DynamoDB, CloudWatch, SNS, and Bedrock can incur usage charges; remove lab resources after validation.

## Key takeaway

This project demonstrates a practical cloud-security principle: **AI assistants should not determine their own data-access privileges.** Deterministic authorization, auditable security events, detection rules, and actionable notifications help reduce the risk of unauthorized customer-data access.

---

**Built as a cloud engineering and cloud security portfolio lab.**
