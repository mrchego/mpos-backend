"""Bulk create and update from CSV. All or nothing: one bad row and nothing is written."""
from dataclasses import dataclass, field

from django.db import IntegrityError, transaction

from lrb.branches.selectors.require_branch import require_branch_id
from lrb.core.exceptions import ApplicationError, AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.products.models import Product, ProductCategory
from lrb.products.services.category_name import clean_category_name
from lrb.products.services.parse_product_csv import parse_product_csv
from lrb.products.services.product_fields import clean_barcode, clean_tax_class
from lrb.products.services.unique_errors import raise_unique_violation


@dataclass
class ImportResult:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    applied: bool = False
    new_categories: list = field(default_factory=list)
    row_errors: list = field(default_factory=list)  # [(line, message)]


def _clean_row(row: dict, *, existing, currency: str) -> dict:
    """Only the values to write. A blank cell on an existing product means "keep it"."""
    values = {}
    name = " ".join(row["name"].split())
    if name or existing is None:
        if not 2 <= len(name) <= 255:
            raise AppValidationError(message="Name must be 2 to 255 characters.", field="name")
        values["name"] = name
    price = row["price"].replace(",", "")
    if price or existing is None:
        if not price:
            raise AppValidationError(message="Price is required for a new product.", field="price")
        values["price"] = validate_money_amount(amount=price, currency=currency, field="price")
    if row["barcode"]:
        if "E+" in row["barcode"].upper():
            raise AppValidationError(
                message="Excel shortened this barcode. Format the column as Text and re-enter it.",
                field="barcode",
            )
        values["barcode"] = clean_barcode(row["barcode"])
    if row["tax_class"] or existing is None:
        values["tax_class"] = clean_tax_class(row["tax_class"])
    return values


@transaction.atomic
def import_products(
    *, company, branch, file, dry_run: bool, update_existing: bool,
    can_change: bool, can_manage_category: bool,
) -> ImportResult:
    branch_id = require_branch_id(getattr(branch, "pk", None))
    if str(branch.company_id) != str(company.pk) or not branch.is_active:
        raise AppValidationError(message="Choose an active branch of this company.", field="branch")
    if update_existing and not can_change:
        raise AppValidationError(message="You cannot update existing products.", field="update_existing")

    rows = parse_product_csv(file=file)
    currency = get_company_currency(company_id=company.pk, lock=True).code
    scope = {"company_id": company.pk, "branch_id": branch_id}

    qs = Product.objects.filter(**scope)
    if not dry_run:
        qs = qs.select_for_update().order_by("pk")
    by_sku = {p.sku: p for p in qs}
    barcode_owner = {p.barcode: p.sku for p in by_sku.values() if p.barcode}
    categories = {c.name.lower(): c for c in ProductCategory.objects.filter(**scope)}

    result = ImportResult()
    seen_skus: set[str] = set()
    plan = []  # (existing | None, sku, values, category key | None)
    new_categories: dict[str, str] = {}

    for line, row in rows:
        try:
            sku = row["sku"]
            if not sku or len(sku) > 100:
                raise AppValidationError(message="SKU must be 1 to 100 characters.", field="sku")
            if sku in seen_skus:
                raise AppValidationError(message=f"SKU {sku} is in the file twice.", field="sku")
            seen_skus.add(sku)

            existing = by_sku.get(sku)
            if existing is not None and not update_existing:
                result.skipped += 1
                continue
            values = _clean_row(row, existing=existing, currency=currency)

            barcode = values.get("barcode")
            if barcode and barcode_owner.setdefault(barcode, sku) != sku:
                raise AppValidationError(
                    message=f"Barcode {barcode} belongs to SKU {barcode_owner[barcode]}.", field="barcode"
                )

            key = None
            if row["category"]:
                category_name = clean_category_name(name=row["category"])
                key = category_name.lower()
                if key not in categories:
                    if not can_manage_category:
                        raise AppValidationError(
                            message=f"Category {category_name} does not exist and you cannot create it.",
                            field="category",
                        )
                    new_categories.setdefault(key, category_name)
            plan.append((existing, sku, values, key))
        except ApplicationError as e:
            result.row_errors.append((line, e.message))

    result.created = sum(1 for p in plan if p[0] is None)
    result.updated = len(plan) - result.created
    result.new_categories = sorted(new_categories.values())
    if dry_run or result.row_errors:
        return result

    try:
        for key, name in new_categories.items():
            categories[key] = ProductCategory.objects.create(company=company, branch=branch, name=name)
        for existing, sku, values, key in plan:
            if key:
                values["category"] = categories[key]
            if existing is None:
                Product.objects.create(company=company, branch=branch, sku=sku, **values)
            elif values:
                for attr, value in values.items():
                    setattr(existing, attr, value)
                existing.save(update_fields=[*values, "updated_at"])
    except IntegrityError as e:
        raise_unique_violation(e)  # someone else wrote the same SKU/barcode meanwhile
    result.applied = True
    return result
