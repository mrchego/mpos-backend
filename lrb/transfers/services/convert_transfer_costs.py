from django.db.models import DecimalField, F, Value
from django.db.models.functions import Now, Round

from lrb.core.quantity import UNIT_COST_PLACES
from lrb.transfers.models import StockTransferLine


def convert_transfer_costs(*, company, rate, to_currency) -> int:
    factor = Value(rate, output_field=DecimalField(max_digits=30, decimal_places=12))
    return StockTransferLine.objects.filter(transfer__company=company).update(
        unit_cost=Round(F("unit_cost") * factor, UNIT_COST_PLACES), updated_at=Now()
    )
