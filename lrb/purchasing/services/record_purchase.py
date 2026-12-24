from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Max

from lrb.branches.models import Branch
from lrb.core.exceptions import AppValidationError
from lrb.core.money.amounts import validate_money_amount
from lrb.core.money.company import get_company_currency
from lrb.core.quantity import validate_quantity
from lrb.inventory.models import MovementType, RawMaterial, StockItem
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.purchasing.models import Purchase, PurchaseKind, PurchaseLine, Supplier
from lrb.purchasing.services.pay_purchase import pay_purchase

PRICE_TOLERANCE = Decimal("1.25")  # flag anything 25% above the expected price


@transaction.atomic
def record_purchase(
    *, company, branch, user, request_id, kind: str, lines: list[dict],
    supplier_id=None, seller_name: str = "", lpo_number: str = "",
    paid=0, method: str = "cash", note: str = "",
) -> Purchase:
    """`lines`: [{raw_material_id, quantity (base units), total (money actually charged)}]."""
    # Locking the branch serialises numbering and makes the retry check race-free.
    Branch.objects.select_for_update().get(pk=branch.pk, company=company)
    existing = Purchase.objects.filter(company=company, request_id=request_id).first()
    if existing:
        return existing

    if kind not in PurchaseKind.values:
        raise AppValidationError(message="Unknown purchase type.", field="kind")
    supplier = None
    if supplier_id:
        supplier = Supplier.objects.filter(pk=supplier_id, company=company).first()
        if supplier is None:
            raise AppValidationError(message="Supplier not found.", field="supplier")
    if kind == PurchaseKind.LPO and supplier is None:
        raise AppValidationError(message="An LPO purchase needs a supplier.", field="supplier")
    if not lines:
        raise AppValidationError(message="Add at least one item.", field="lines")

    ids = [str(line["raw_material_id"]) for line in lines]
    if len(set(ids)) != len(ids):
        raise AppValidationError(message="Each item can appear only once.", field="lines")
    materials = {
        str(m.pk): m
        for m in RawMaterial.objects.filter(pk__in=ids, company=company, branch=branch, is_active=True)
    }
    if len(materials) != len(ids):
        raise AppValidationError(message="An item is not available in this branch.", field="lines")

    currency = get_company_currency(company_id=company.pk, lock=True).code
    cleaned = []
    for line in lines:
        material = materials[str(line["raw_material_id"])]
        quantity = validate_quantity(value=line["quantity"], field="quantity")
        total = validate_money_amount(amount=line["total"], currency=currency, field="total")
        if quantity <= 0 or total <= 0:
            raise AppValidationError(message="Quantity and cost must be above zero.", field="lines")
        # People know what they paid, not the price of one ml, so we derive it.
        unit_cost = (total / quantity).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        cleaned.append((material, quantity, unit_cost, total))

    last = Purchase.objects.filter(branch=branch).aggregate(n=Max("number"))["n"] or 0
    purchase = Purchase.objects.create(
        company=company, branch=branch, number=last + 1, kind=kind, supplier=supplier,
        seller_name=(seller_name or "").strip()[:120], lpo_number=(lpo_number or "").strip()[:60],
        total=sum(c[3] for c in cleaned), note=(note or "").strip()[:500],
        price_flag=any(
            m.buying_price and cost > m.buying_price * PRICE_TOLERANCE for m, _, cost, _ in cleaned
        ),
        request_id=request_id, created_by=user,
    )

    # Same lock order as consume_recipe, so a sale and a delivery can't deadlock.
    list(StockItem.objects.select_for_update()
         .filter(pk__in=[c[0].stock_item_id for c in cleaned]).order_by("pk"))
    for material, quantity, unit_cost, total in cleaned:
        PurchaseLine.objects.create(
            purchase=purchase, raw_material=material, quantity=quantity, unit_cost=unit_cost, total=total
        )
        post_stock_movement(
            company_id=str(company.pk), branch_id=str(branch.pk), stock_item_id=material.stock_item_id,
            movement_type=MovementType.PURCHASE, quantity=quantity, unit_cost=unit_cost,
            reference_type="purchase", reference_id=purchase.pk, user=user,
        )

    paid = validate_money_amount(amount=paid, currency=currency, field="paid")
    if kind == PurchaseKind.QUICK and paid != purchase.total:
        raise AppValidationError(message="A quick purchase is paid in full.", field="paid")
    if paid > 0:
        purchase = pay_purchase(
            company_id=str(company.pk), branch_id=str(branch.pk), purchase_id=purchase.pk,
            amount=paid, method=method, user=user,
        )
    return purchase
