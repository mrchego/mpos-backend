"""Data migration for EXISTING companies (run by `migrate_schemas`, once per tenant schema).

1. Every company gets its primary branch ("Main Branch") if it has none.
2. Every existing non-founder user is given access to it, so nobody is locked out the moment
   this ships. Founders/co-founders need no rows (they can enter every branch).

New companies get the same branch from create_company(); the services are idempotent.

Run `python manage.py makemigrations branches` FIRST: that creates 0001_initial. If Django
names it differently, fix the dependency below.
"""
from django.db import connection, migrations


def create_primary_branch_and_access(apps, schema_editor):
    Company = apps.get_model("company", "Company")
    Branch = apps.get_model("branches", "Branch")
    BranchAccess = apps.get_model("branches", "BranchAccess")
    User = apps.get_model("accounts", "User")
    Product = apps.get_model("products", "Product")

    company = Company.objects.filter(schema_name=connection.schema_name).first()
    if company is None:
        return

    # Brand-new schema (company registration): nothing to migrate, and create_company()
    # makes the primary branch itself. Touching tables here breaks the later ALTERs.
    if not User.objects.filter(company=company).exists() and not Product.objects.exists():
        return

    branch = Branch.objects.filter(company=company, is_primary=True).first()
    if branch is None:
        branch = Branch.objects.create(
            company=company, name="Main Branch", code="MAIN",
            phone=company.phone, email=company.email,
            city=company.city, address=company.address,
            is_primary=True, is_active=True,
        )

    staff = User.objects.filter(company=company, is_founder=False, is_cofounder=False)
    BranchAccess.objects.bulk_create(
        [BranchAccess(company=company, branch=branch, user=u) for u in staff],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):
    dependencies = [("branches", "0001_initial"), ("products", "0002_alter_product_price"),]
    operations = [
        migrations.RunPython(create_primary_branch_and_access, migrations.RunPython.noop),
    ]
