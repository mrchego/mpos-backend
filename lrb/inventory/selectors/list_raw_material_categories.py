from typing import Optional

from lrb.core.pagination import paginate_queryset
from lrb.core.tenancy import require_company_id
from lrb.inventory.models import RawMaterialCategory


def list_raw_material_categories(
    *, company_id: str, search: Optional[str] = None,
    limit: Optional[int] = None, offset: int = 0,
):
    company_id = require_company_id(company_id)
    qs = RawMaterialCategory.objects.filter(company_id=company_id)
    if search:
        qs = qs.filter(name__icontains=search)
    return paginate_queryset(qs.order_by("name"), limit=limit, offset=offset)
