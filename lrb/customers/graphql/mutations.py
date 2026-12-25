from dataclasses import asdict

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.customers.graphql import inputs
from lrb.customers.graphql.payloads import CustomerPayload
from lrb.customers.services.create_customer import create_customer
from lrb.customers.services.record_credit_entry import record_credit_entry
from lrb.customers.services.set_customer_active import set_customer_active
from lrb.customers.services.update_customer import update_customer
from lrb.customers.services.wallet import pay_debt_from_wallet, record_wallet_entry


def _run(action) -> CustomerPayload:
    try:
        action()
        return CustomerPayload(success=True)
    except ApplicationError as e:
        return CustomerPayload(success=False, errors=[format_application_error(e)])


@strawberry.type
class CustomerMutation:
    @strawberry.mutation
    @require_permission("customers.manage_customer")
    def create_customer(self, info: strawberry.Info, input: inputs.CreateCustomerInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: create_customer(company=user.company, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.manage_customer")
    def update_customer(self, info: strawberry.Info, input: inputs.UpdateCustomerInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: update_customer(company_id=user.company_id, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.manage_customer")
    def set_customer_active(self, info: strawberry.Info, customer_id: strawberry.ID,
                            is_active: bool) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: set_customer_active(
            company_id=user.company_id, customer_id=customer_id, is_active=is_active))

    @strawberry.mutation
    @require_permission("customers.give_credit")
    def record_customer_debt(self, info: strawberry.Info, input: inputs.CreditEntryInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: record_credit_entry(
            company_id=user.company_id, user=user, repayment=False, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.receive_repayment")
    def record_customer_repayment(self, info: strawberry.Info, input: inputs.CreditEntryInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: record_credit_entry(
            company_id=user.company_id, user=user, repayment=True, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.manage_wallet")
    def deposit_to_wallet(self, info: strawberry.Info, input: inputs.WalletEntryInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: record_wallet_entry(
            company_id=user.company_id, user=user, refund=False, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.manage_wallet")
    def refund_from_wallet(self, info: strawberry.Info, input: inputs.WalletEntryInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: record_wallet_entry(
            company_id=user.company_id, user=user, refund=True, **asdict(input)))

    @strawberry.mutation
    @require_permission("customers.receive_repayment")
    def pay_debt_from_wallet(self, info: strawberry.Info, input: inputs.PayFromWalletInput) -> CustomerPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: pay_debt_from_wallet(company_id=user.company_id, user=user, **asdict(input)))
