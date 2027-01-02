from django.contrib import admin

from lrb.core.admin import BaseModelAdmin
from lrb.invoicing.models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(BaseModelAdmin):
    list_display = ["number", "branch", "customer", "status", "total", "issued_on"]

    # Read-only: an issued invoice already moved the customer's balance.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
