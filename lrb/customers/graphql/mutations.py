from dataclasses import asdict

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.customers.graphql.inputs import CreateCustomerInput, CreditEntryInput
from lrb.customers.graphql.payloads import CustomerPayload
from lrb.customers.services.create_customer import create_customer
from lrb.customers.services.record_credit_entry import record_credit_entry


def _run(action) -> CustomerPayload:
    try:
        action()
        return CustomerPayload(success=True)
    except ApplicationError as e:
        return CustomerPayload(success=False, errors=[format_application_error(e)])


def _record(info, input: CreditEntryInput, *, repayment: bool) -> CustomerPayload:
    user = get_current_user_or_raise(info)
    return _run(lambda: record_credit_entry(
        company_id=user.company_id, user=user, repayment=repayment, **asdict(input)))


@strawberry.type
class CustomerMutation:
    @strawberry.mutation
    @require_permission("customers.manage_customer")
    def create_customer(self, info: strawberry.Info, input: CreateCustomerInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: create_customer(company=user.company, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.give_credit")
    def record_customer_debt(self, info: strawberry.Info, input: CreditEntryInput) -> CustomerPayload:
        return _record(info, input, repayment=False)

    @strawberry.mutation
    @require_permission("customers.receive_repayment")
    def record_customer_repayment(self, info: strawberry.Info, input: CreditEntryInput) -> CustomerPayload:
        return _record(info, input, repayment=True)
