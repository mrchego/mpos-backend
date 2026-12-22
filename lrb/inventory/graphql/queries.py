from typing import List, Optional

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.graphql.clock import DateRangeInput
from lrb.inventory.graphql.inputs import RawMaterialIdInput
from lrb.inventory.graphql.types import (
    InventoryReportRowType,
    RawMaterialCategoryConnection,
    RawMaterialConnection,
    RawMaterialType,
    StockMovementConnection,
    StockSummaryType,
)
from lrb.inventory.selectors.cached_stock_summary import get_cached_stock_summary
from lrb.inventory.selectors.get_inventory_report import get_inventory_report
from lrb.inventory.selectors.get_raw_material import get_raw_material
from lrb.inventory.selectors.list_raw_material_categories import list_raw_material_categories
from lrb.inventory.selectors.list_raw_materials import list_raw_materials
from lrb.inventory.selectors.list_stock_movements import list_stock_movements


@strawberry.type
class InventoryQuery:
    @strawberry.field
    @require_permission("inventory.view_rawmaterial")
    def raw_material(
        self, info: strawberry.Info, input: RawMaterialIdInput
    ) -> Optional[RawMaterialType]:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        return get_raw_material(
            raw_material_id=input.raw_material_id,
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
        )

    @strawberry.field
    @require_permission("inventory.view_rawmaterial")
    def raw_materials(
        self,
        info: strawberry.Info,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        category_id: Optional[strawberry.ID] = None,
        low_stock_only: bool = False,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> RawMaterialConnection:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        items, total_count = list_raw_materials(
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
            is_active=is_active,
            search=search,
            category_id=category_id,
            low_stock_only=low_stock_only,
            limit=limit,
            offset=offset,
        )
        return RawMaterialConnection(items=items, total_count=total_count)

    @strawberry.field
    @require_permission("inventory.view_rawmaterial")
    def raw_material_categories(
        self,
        info: strawberry.Info,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> RawMaterialCategoryConnection:
        current = get_current_user_or_raise(info)
        items, total_count = list_raw_material_categories(
            company_id=str(current.company_id), search=search, limit=limit, offset=offset
        )
        return RawMaterialCategoryConnection(items=items, total_count=total_count)

    @strawberry.field
    @require_permission("inventory.view_stock")
    def stock_movements(
        self,
        info: strawberry.Info,
        raw_material_id: Optional[strawberry.ID] = None,
        movement_type: Optional[str] = None,
        occurred: Optional[DateRangeInput] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> StockMovementConnection:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        items, total_count = list_stock_movements(
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
            raw_material_id=raw_material_id,
            movement_type=movement_type,
            occurred=occurred.to_domain() if occurred else None,
            limit=limit,
            offset=offset,
        )
        return StockMovementConnection(items=items, total_count=total_count)

    @strawberry.field
    @require_permission("inventory.view_stock")
    def inventory_report(
        self, info: strawberry.Info, period: Optional[DateRangeInput] = None
    ) -> List[InventoryReportRowType]:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        rows = get_inventory_report(
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
            period=period.to_domain() if period else None,
        )
        return [InventoryReportRowType(**row) for row in rows]

    @strawberry.field
    @require_permission("inventory.view_rawmaterial")
    def stock_summary(self, info: strawberry.Info) -> StockSummaryType:
        current = get_current_user_or_raise(info)
        branch = get_active_branch(info, user=current)
        data = get_cached_stock_summary(
            company_id=str(current.company_id), branch_id=str(branch.pk)
        )
        return StockSummaryType(**data)
