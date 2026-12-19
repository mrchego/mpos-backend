from django.core.management.base import BaseCommand

from lrb.company.models.company import Company
from lrb.company.services.lookup_keys import sync_company_lookup_keys


class Command(BaseCommand):
    help = "Create POS lookup keys (company email + founder emails) for every existing company."

    def handle(self, *args, **options):
        n = 0
        for company in Company.objects.exclude(schema_name="public"):
            sync_company_lookup_keys(company=company)
            n += 1
        self.stdout.write(self.style.SUCCESS(f"Synced lookup keys for {n} companies."))
