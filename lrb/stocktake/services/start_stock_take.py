from django.db import IntegrityError, transaction

from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.inventory.models import RawMaterial
from lrb.stocktake.models import StockTake, StockTakeLine

ALREADY_OPEN = "This branch already has an open stock take. Post or cancel it first."


@transaction.atomic
def start_stock_take(*, company, branch, note: str = "", user=None) -> StockTake:
    if branch.company_id != company.pk or not branch.is_active:
        raise AppValidationError(message="Choose an active branch of this company.", field="branch")

    materials = list(
        RawMaterial.objects.filter(company=company, branch=branch, is_active=True).only("pk")
    )
    if not materials:
        raise AppValidationError(message="There are no active raw materials to count.")

    try:
        with transaction.atomic():
            stock_take = StockTake.objects.create(
                company=company, branch=branch, note=(note or "").strip(), created_by=user
            )
    except IntegrityError:
        raise BusinessRuleViolationError(message=ALREADY_OPEN)

    StockTakeLine.objects.bulk_create(
        [StockTakeLine(stock_take=stock_take, material=m) for m in materials]
    )
    return stock_take
