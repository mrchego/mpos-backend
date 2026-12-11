from django.contrib import admin

from lrb.branches.models import Branch, BranchAccess
from lrb.core.admin import BaseModelAdmin


@admin.register(Branch)
class BranchAdmin(BaseModelAdmin):
    list_display = ["name", "code", "company", "is_primary", "is_active", "created_at"]
    list_filter = ["is_primary", "is_active", "company"]
    search_fields = ["name", "code"]


@admin.register(BranchAccess)
class BranchAccessAdmin(BaseModelAdmin):
    list_display = ["user", "branch", "company", "created_at"]
    list_filter = ["company", "branch"]
