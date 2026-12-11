import boto3
from decimal import Decimal

# Connect to DynamoDB in Northern Virginia
dynamodb = boto3.resource(
    "dynamodb",
    region_name="us-east-1"
)

# Select our fictional banking database
table = dynamodb.Table("SecureBank-Customers")


def get_customer(customer_id):
    """
    Retrieve a fictional customer from DynamoDB.
    For local development only; not an authenticated API.
    """

    response = table.get_item(
        Key={"customer_id": customer_id}
    )

    customer = response.get("Item")

    if customer is None:
        return {"error": "Customer not found"}

    return customer


if __name__ == "__main__":

    # Test 1: Retrieve James Carter
    print("\nTEST 1: James Carter")
    print(get_customer("CUST-001"))

    # Test 2: Retrieve Sarah Williams
    print("\nTEST 2: Sarah Williams")
    print(get_customer("CUST-002"))

    # Test 3: Retrieve Michael Brown
    print("\nTEST 3: Michael Brown")
    print(get_customer("CUST-003"))

    # Test 4: Retrieve a nonexistent customer
    print("\nTEST 4: Invalid Customer")
    print(get_customer("CUST-999"))