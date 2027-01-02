from lrb.core.exceptions import BusinessRuleViolationError, ErrorCode

_MESSAGES = {
    "unique_product_sku_per_branch": "A product with this SKU already exists in this branch.",
    "unique_product_barcode_per_branch": "A product with this barcode already exists in this branch.",
}


def raise_unique_violation(error) -> None:
    """Turn a known constraint into a friendly error; re-raise anything else."""
    for constraint, message in _MESSAGES.items():
        if constraint in str(error):
            raise BusinessRuleViolationError(message=message, code=ErrorCode.BUSINESS_RULE)
    raise error
