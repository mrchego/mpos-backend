from typing import List

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.customers.graphql.types import CustomerType
from lrb.customers.selectors.list_customers import list_customers


@strawberry.type
class CustomerQuery:
    @strawberry.field
    @require_permission("customers.view_customer")
    def customers(self, info: strawberry.Info) -> List[CustomerType]:
        user = get_current_user_or_raise(info)
        return [
            CustomerType(id=c.pk, name=c.name, phone=c.phone, credit_limit=c.credit_limit, balance=c.balance)
            for c in list_customers(company_id=user.company_id)
        ]
