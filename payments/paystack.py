"""Paystack payment gateway integration."""
import os
import uuid
import requests
from dotenv import load_dotenv

load_dotenv()

PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY")
PAYSTACK_BASE_URL = os.getenv(
    "PAYSTACK_BASE_URL",
    "https://api.paystack.co"
)

HEADERS = {
    "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
    "Content-Type": "application/json",
}


def initialize_transaction(
    email: str,
    amount_naira: float,
    reference: str = None,
    callback_url: str = None
):
    """
    Initialize a Paystack transaction.
    Amount should be in Naira; this function converts to kobo.
    """

    if reference is None:
        reference = f"DEL-{uuid.uuid4().hex[:16].upper()}"

    payload = {
        "email": email,
        "amount": int(float(amount_naira) * 100),
        "reference": reference,
        "currency": "NGN",
    }

    if callback_url:
        payload["callback_url"] = callback_url

    response = requests.post(
        f"{PAYSTACK_BASE_URL}/transaction/initialize",
        json=payload,
        headers=HEADERS,
        timeout=30,
    )

    return response.json(), reference


def verify_transaction(reference: str):
    """Verify a Paystack transaction by reference."""

    response = requests.get(
        f"{PAYSTACK_BASE_URL}/transaction/verify/{reference}",
        headers=HEADERS,
        timeout=30,
    )

    return response.json()


def refund_transaction(
    transaction_id: str,
    amount_naira: float = None
):
    """Initiate a refund on a Paystack transaction."""

    payload = {
        "transaction": transaction_id
    }

    if amount_naira:
        payload["amount"] = int(float(amount_naira) * 100)

    response = requests.post(
        f"{PAYSTACK_BASE_URL}/refund",
        json=payload,
        headers=HEADERS,
        timeout=30,
    )

    return response.json()