from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from lrb.core.exceptions import AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.core.phone import normalize_phone


def clean_details(*, company_id, name, phone, credit_limit, email="", address="", tax_id="", notes="") -> dict:
    name = (name or "").strip()
    if not name:
        raise AppValidationError(message="Enter the customer's name.", field="name")
    email = (email or "").strip().lower()
    if email:
        try:
            validate_email(email)
        except ValidationError:
            raise AppValidationError(message="Enter a valid email.", field="email")
    currency = get_company_currency(company_id=company_id, lock=True).code
    return {
        "name": name[:120],
        "phone": normalize_phone(value=phone, field="phone"),
        "credit_limit": validate_money_amount(amount=credit_limit, currency=currency, field="credit_limit"),
        "email": email,
        "address": (address or "").strip()[:200],
        "tax_id": (tax_id or "").strip().upper()[:30],
        "notes": (notes or "").strip()[:500],
    }
