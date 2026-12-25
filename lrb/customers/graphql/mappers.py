from lrb.customers.graphql import types

_FIELDS = ("name", "phone", "email", "address", "tax_id", "notes", "is_active",
           "credit_limit", "balance", "wallet_balance")


def customer_type(c) -> types.CustomerType:
    return types.CustomerType(id=c.pk, **{f: getattr(c, f) for f in _FIELDS})


def statement_type(data: dict) -> types.StatementType:
    return types.StatementType(
        opening=data["opening"], closing=data["closing"],
        ageing=types.AgeingType(**data["ageing"]),
        rows=[types.StatementRowType(**row) for row in data["rows"]],
    )
