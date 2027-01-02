from django.contrib import admin

from lrb.core.admin import BaseModelAdmin
from lrb.stocktake.models import StockTake


@admin.register(StockTake)
class StockTakeAdmin(BaseModelAdmin):
    list_display = ["id", "branch", "status", "created_at", "posted_at"]

    # Read-only: a posted count already moved stock.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
