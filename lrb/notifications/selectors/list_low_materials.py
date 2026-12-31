from django.db.models import F

from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterial


def list_low_materials(*, company_id):
    return RawMaterial.objects.filter(
        company_id=require_company_id(company_id),
        is_active=True,
        reorder_level__gt=0,
        stock_item__quantity_on_hand__lte=F("reorder_level"),
    ).select_related("stock_item")
