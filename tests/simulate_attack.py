import sys
import os
import time

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "src")
    )
)

from security_gateway import secure_get_customer

print("Starting unauthorized access simulation...")

for attempt in range(1, 6):

    result = secure_get_customer(
        session_id="session-james",
        requested_customer_id="CUST-002"
    )

    print(f"Attempt {attempt}: {result['status']}")

    time.sleep(1)

print("Simulation completed.")