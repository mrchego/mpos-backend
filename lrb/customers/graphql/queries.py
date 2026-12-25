import datetime
from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.core.pagination import paginate_queryset
from lrb.customers.graphql import types
from lrb.customers.graphql.mappers import customer_type, statement_type
from lrb.customers.selectors.get_cached_receivables_summary import get_cached_receivables_summary
from lrb.customers.selectors.get_customer_profile import get_customer_profile
from lrb.customers.selectors.get_customer_statement import get_customer_statement
from lrb.customers.selectors.get_wallet import list_wallet_entries
from lrb.customers.selectors.list_customers import list_customers


def _profile(info, customer_id):
    user = get_current_user_or_raise(info)
    return get_customer_profile(company_id=user.company_id, customer_id=customer_id)


@strawberry.type
class CustomerQuery:
    @strawberry.field
    @require_permission("customers.view_customer")
    def customer_page(self, info: strawberry.Info, search: str = "", owing_only: bool = False,
                      limit: int = 20, offset: int = 0) -> types.CustomerPageType:
        user = get_current_user_or_raise(info)
        items, total = paginate_queryset(
            list_customers(company_id=user.company_id, search=search.strip(), owing_only=owing_only),
            limit=limit, offset=offset)
        return types.CustomerPageType(items=[customer_type(c) for c in items], total_count=total)

    @strawberry.field
    @require_permission("customers.view_customer")
    def customer(self, info: strawberry.Info, id: strawberry.ID) -> Optional[types.CustomerType]:
        found = _profile(info, id)
        return customer_type(found) if found else None

    @strawberry.field
    @require_permission("customers.view_customer")
    def customer_statement(self, info: strawberry.Info, customer_id: strawberry.ID,
                           start: Optional[datetime.date] = None,
                           end: Optional[datetime.date] = None) -> Optional[types.StatementType]:
        found = _profile(info, customer_id)
        return statement_type(get_customer_statement(customer=found, start=start, end=end)) if found else None

    @strawberry.field
    @require_permission("customers.view_customer")
    def customer_wallet_entries(self, info: strawberry.Info,
                                customer_id: strawberry.ID) -> List[types.WalletEntryType]:
        found = _profile(info, customer_id)
        rows = list_wallet_entries(customer=found)[:100] if found else []
        return [types.WalletEntryType(id=e.pk, created_at=e.created_at, note=e.note,
                                      method=e.method, amount=e.amount) for e in rows]

    @strawberry.field
    @require_permission("customers.view_customer")
    def receivables_summary(self, info: strawberry.Info) -> types.ReceivablesSummaryType:
        user = get_current_user_or_raise(info)
        return types.ReceivablesSummaryType(**get_cached_receivables_summary(company_id=str(user.company_id)))
