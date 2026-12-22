from django.contrib import admin

from lrb.core.admin import BaseModelAdmin
from lrb.inventory.models import (
    RawMaterial,
    RawMaterialCategory,
    StockItem,
    StockMovement,
)


@admin.register(RawMaterialCategory)
class RawMaterialCategoryAdmin(BaseModelAdmin):
    list_display = ["name", "company", "created_at"]
    search_fields = ["name"]


@admin.register(RawMaterial)
class RawMaterialAdmin(BaseModelAdmin):
    list_display = ["name", "code", "branch", "company", "buying_price", "is_active"]
    list_filter = ["is_active", "company", "branch"]
    search_fields = ["name", "code"]


@admin.register(StockItem)
class StockItemAdmin(BaseModelAdmin):
    list_display = ["id", "kind", "branch", "unit", "quantity_on_hand", "average_cost"]
    list_filter = ["kind", "branch"]


@admin.register(StockMovement)
class StockMovementAdmin(BaseModelAdmin):
    """Read-only: the ledger is append-only, so the admin may look but never touch."""

    list_display = ["occurred_at", "movement_type", "quantity", "unit_cost", "stock_item", "branch"]
    list_filter = ["movement_type", "branch"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
