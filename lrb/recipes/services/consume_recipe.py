"""For the sales app (next phases): deduct ingredients and return the cost of goods."""
from decimal import Decimal

from django.db import transaction

from lrb.core.quantity import quantize_quantity, validate_quantity
from lrb.inventory.models import MovementType, StockItem
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.recipes.selectors.list_recipes import recipes_for_branch


@transaction.atomic
def consume_recipe(
    *, company_id: str, branch_id: str, product_id: str, portions,
    reference_type: str, reference_id, user=None,
) -> Decimal | None:
    """Returns None if the product has no recipe. Raises (and rolls back) if stock is short.

    A sale with several products must lock all their stock items first, in pk order.
    """
    recipe = recipes_for_branch(company_id=company_id, branch_id=branch_id).filter(
        product_id=product_id
    ).first()
    if recipe is None:
        return None
    portions = validate_quantity(value=portions, field="portions")
    lines = sorted(recipe.lines.all(), key=lambda l: str(l.raw_material.stock_item_id))
    # Same lock order everywhere = no deadlocks between tills.
    list(
        StockItem.objects.select_for_update()
        .filter(pk__in=[l.raw_material.stock_item_id for l in lines])
        .order_by("pk")
    )
    cogs = Decimal(0)
    for line in lines:
        quantity = quantize_quantity(line.quantity * portions / recipe.yield_quantity)
        if quantity <= 0:
            continue
        movement = post_stock_movement(
            company_id=company_id, branch_id=branch_id,
            stock_item_id=line.raw_material.stock_item_id,
            movement_type=MovementType.USAGE, quantity=quantity,
            reference_type=reference_type, reference_id=reference_id, user=user,
        )
        cogs += abs(movement.quantity) * movement.unit_cost
    return cogs
