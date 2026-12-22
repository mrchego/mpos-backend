from django.db.models import DecimalField, F, Value
from django.db.models.functions import Now, Round

from lrb.core.quantity import UNIT_COST_PLACES
from lrb.inventory.models import RawMaterial, StockItem, StockMovement


def convert_inventory_costs(*, company, rate, to_currency) -> int:
    """Currency switch: rescale every stored cost by the rate, in the database.

    Costs keep UNIT_COST_PLACES decimals whatever the currency (see core/quantity.py), so
    unlike product prices they do not round to the currency's own decimals. The ledger is
    append-only for users; this is the one sanctioned bulk rewrite, because leaving old
    rows in the old currency would make every old cost-of-goods figure wrong.
    """
    factor = Value(rate, output_field=DecimalField(max_digits=30, decimal_places=12))
    changed = StockItem.objects.filter(company=company).update(
        average_cost=Round(F("average_cost") * factor, UNIT_COST_PLACES), updated_at=Now()
    )
    changed += RawMaterial.objects.filter(company=company).update(
        buying_price=Round(F("buying_price") * factor, UNIT_COST_PLACES), updated_at=Now()
    )
    # queryset.update() skips StockMovement.save(), which is what blocks edits - on purpose.
    changed += StockMovement.objects.filter(company=company).update(
        unit_cost=Round(F("unit_cost") * factor, UNIT_COST_PLACES), updated_at=Now()
    )
    return changed
