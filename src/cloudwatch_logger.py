import boto3
import json
import time
from datetime import datetime, timezone



REGION = "us-east-1"
LOG_GROUP = "/securebank/security-gateway"
LOG_STREAM = "security-events"

cloudwatch = boto3.client(
    "logs",
    region_name=REGION
)


def send_security_event(customer_id, decision, reason=None, session_id=None):
    """
    Send a structured security event to AWS CloudWatch.
    """

    event = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "event_type": "CUSTOMER_ACCESS",
    "session_id": session_id,
    "customer_id": customer_id,
    "decision": decision,
    "reason": reason
}

    # Check whether our log stream already exists
    streams = cloudwatch.describe_log_streams(
        logGroupName=LOG_GROUP,
        logStreamNamePrefix=LOG_STREAM
    )

    stream_exists = any(
        stream["logStreamName"] == LOG_STREAM
        for stream in streams["logStreams"]
    )

    if not stream_exists:
        cloudwatch.create_log_stream(
            logGroupName=LOG_GROUP,
            logStreamName=LOG_STREAM
        )

    cloudwatch.put_log_events(
        logGroupName=LOG_GROUP,
        logStreamName=LOG_STREAM,
        logEvents=[
            {
                "timestamp": int(time.time() * 1000),
                "message": json.dumps(event)
            }
        ]
    )

    print("Security event successfully sent to CloudWatch!")


if __name__ == "__main__":

    send_security_event(
        customer_id="CUST-002",
        decision="DENIED",
        reason="UNAUTHORIZED_ACCESS"
    )