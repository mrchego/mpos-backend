from django.db import transaction
from django.db.models import DecimalField, F, Value
from django.db.models.functions import Now, Round

from lrb.core.quantity import UNIT_COST_PLACES
from lrb.stocktake.models import StockTakeLine


@transaction.atomic
def convert_stock_take_costs(*, company, rate, to_currency) -> int:
    factor = Value(rate, output_field=DecimalField(max_digits=30, decimal_places=12))
    return StockTakeLine.objects.filter(stock_take__company=company).update(
        unit_cost=Round(F("unit_cost") * factor, UNIT_COST_PLACES), updated_at=Now()
    )
