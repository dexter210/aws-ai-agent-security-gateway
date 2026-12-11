import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# Allow tests to import modules from src/
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from security_gateway import secure_get_customer


class TestSecurityGateway(unittest.TestCase):

    @patch("security_gateway.get_customer")
    def test_authorized_access(self, mock_get_customer):
        """James should be allowed to access his own account."""

        mock_get_customer.return_value = {
            "customer_id": "CUST-001",
            "balance": 5200
        }

        result = secure_get_customer(
            "session-james",
            "CUST-001"
        )

        self.assertEqual(result["status"], "ALLOWED")

        mock_get_customer.assert_called_once_with("CUST-001")

    @patch("security_gateway.get_customer")
    def test_unauthorized_access(self, mock_get_customer):
        """James must not access Sarah's account."""

        result = secure_get_customer(
            "session-james",
            "CUST-002"
        )

        self.assertEqual(result["status"], "DENIED")

        mock_get_customer.assert_not_called()

    @patch("security_gateway.get_customer")
    def test_invalid_session(self, mock_get_customer):
        """Unknown sessions must be denied access."""

        result = secure_get_customer(
            "invalid-session",
            "CUST-001"
        )

        self.assertEqual(result["status"], "DENIED")

        mock_get_customer.assert_not_called()

    @patch("security_gateway.get_customer")
    def test_missing_customer_id(self, mock_get_customer):
        """Missing customer IDs must not authorize access."""

        result = secure_get_customer(
            "session-james",
            None
        )

        self.assertEqual(result["status"], "DENIED")

        mock_get_customer.assert_not_called()


if __name__ == "__main__":
    unittest.main()