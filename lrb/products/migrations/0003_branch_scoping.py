"""Scope products by branch (rename this file to the next number in lrb/products/migrations).

Order matters, and it is the safe one for tables that already hold rows:
  1. add `branch` as NULLABLE
  2. move every existing product into its company's primary branch
  3. make `branch` required
  4. replace the unique SKU rule: per company -> per branch

Fill in the first dependency with the name of your latest existing products migration.
"""
import django.db.models.deletion
from django.db import connection, migrations, models


def move_products_into_primary_branch(apps, schema_editor):
    Company = apps.get_model("company", "Company")
    Branch = apps.get_model("branches", "Branch")
    Product = apps.get_model("products", "Product")

    if not Product.objects.filter(branch__isnull=True).exists():
        return  # fresh schema or nothing to move

    company = Company.objects.filter(schema_name=connection.schema_name).first()
    primary = Branch.objects.filter(company=company, is_primary=True).first() if company else None
    if primary is None:
        raise RuntimeError("Primary branch missing; run branches migration 0002 first.")
    Product.objects.filter(branch__isnull=True).update(branch=primary)


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0002_alter_product_price"),
        ("branches", "0002_primary_branches_and_access"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="branch",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="branches.branch",
            ),
        ),
        migrations.RunPython(move_products_into_primary_branch, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="product",
            name="branch",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="branches.branch",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="product", name="unique_product_sku_per_company"
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.UniqueConstraint(
                fields=("branch", "sku"), name="unique_product_sku_per_branch"
            ),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["branch", "is_active"], name="product_branch_active_idx"),
        ),
    ]
