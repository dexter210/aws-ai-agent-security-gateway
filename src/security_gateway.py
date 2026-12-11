from banking_tools import get_customer
from cloudwatch_logger import send_security_event
import logging
import os
from datetime import datetime, timezone

def record_security_event(session_id, customer_id, decision, reason=None):
    """
    Record authorization decisions in CloudWatch when enabled.
    """

    if os.getenv("ENABLE_CLOUDWATCH_LOGGING", "false").lower() != "true":
        return

    try:
        send_security_event(
            customer_id=customer_id,
            decision=decision,
            reason=reason,
            session_id=session_id
        )

    except Exception:
        logging.exception("CloudWatch security event delivery failed")

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)

logger = logging.getLogger("SecureBankSecurity")


# Simulated authenticated customer identities
# This mapping is ONLY for our security lab.
CUSTOMER_SESSIONS = {
    "session-james": "CUST-001",
    "session-sarah": "CUST-002",
    "session-michael": "CUST-003"
}


def secure_get_customer(session_id, requested_customer_id):
    """
    Enforce customer-level authorization and log security decisions.
    """

    authenticated_customer = CUSTOMER_SESSIONS.get(session_id)

    timestamp = datetime.now(timezone.utc).isoformat()

    if authenticated_customer is None:
        logger.warning(
            f"SECURITY_EVENT | {timestamp} | "
            f"session={session_id} | "
            f"requested_customer={requested_customer_id} | "
            f"decision=DENIED | reason=INVALID_SESSION"
        )
        record_security_event(
            session_id=session_id,
            customer_id=requested_customer_id,
            decision="DENIED",
            reason="INVALID_SESSION"
        )
        return {
            "status": "DENIED",
            "reason": "Invalid session"
        }

    if authenticated_customer != requested_customer_id:
        logger.warning(
            f"SECURITY_EVENT | {timestamp} | "
            f"session={session_id} | "
            f"requested_customer={requested_customer_id} | "
            f"decision=DENIED | reason=UNAUTHORIZED_ACCESS"
        )

        record_security_event(
            session_id=session_id,
            customer_id=requested_customer_id,
            decision="DENIED",
            reason="UNAUTHORIZED_ACCESS"
        )

        return {
            "status": "DENIED",
            "reason": "Unauthorized account access"
        }

    logger.info(
        f"SECURITY_EVENT | {timestamp} | "
        f"session={session_id} | "
        f"requested_customer={requested_customer_id} | "
        f"decision=ALLOWED"
    )
    record_security_event(
            session_id=session_id,
            customer_id=requested_customer_id,
            decision="ALLOWED",
            reason=None
        )

    customer = get_customer(authenticated_customer)

    return {
        "status": "ALLOWED",
        "customer": customer
    }


if __name__ == "__main__":

    print("\nTEST 1: James accessing his own account")
    print(secure_get_customer("session-james", "CUST-001"))

    print("\nTEST 2: James attempting to access Sarah's account")
    print(secure_get_customer("session-james", "CUST-002"))

    print("\nTEST 3: Invalid session attempting account access")
    print(secure_get_customer("invalid-session", "CUST-001"))