from django.core.management import call_command
from django.core.management.base import BaseCommand
from django_tenants.utils import get_tenant_model, schema_context


class Command(BaseCommand):
    help = "Run sync_permissions for every tenant"

    def handle(self, *args, **options):
        tenants = get_tenant_model().objects.exclude(schema_name="public")
        for tenant in tenants:
            self.stdout.write(tenant.schema_name)
            with schema_context(tenant.schema_name):
                call_command("sync_permissions")