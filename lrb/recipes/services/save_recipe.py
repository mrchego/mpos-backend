from django.db import transaction

from lrb.core.exceptions import AppValidationError
from lrb.core.quantity import validate_quantity
from lrb.inventory.models import RawMaterial
from lrb.products.selectors.get_product import get_product
from lrb.recipes.models import Recipe, RecipeLine


@transaction.atomic
def save_recipe(*, company, branch, product_id: str, yield_quantity, lines: list[dict], must_exist: bool) -> Recipe:
    """Create the product's recipe, or replace it. Past sales are unaffected."""
    # Locking the product stops two people creating its recipe at once.
    product = get_product(
        product_id=product_id, company_id=str(company.pk), branch_id=str(branch.pk), for_update=True
    )
    if product is None:
        raise AppValidationError(message="Product not found.", field="product_id")
    exists = Recipe.objects.filter(product=product).exists()
    if exists and not must_exist:
        raise AppValidationError(message="This product already has a recipe.", field="product_id")
    if must_exist and not exists:
        raise AppValidationError(message="Recipe not found.", field="product_id")
    yield_quantity = validate_quantity(value=yield_quantity, field="yield_quantity")
    if yield_quantity <= 0:
        raise AppValidationError(message="Yield must be more than zero.", field="yield_quantity")
    if not lines:
        raise AppValidationError(message="Add at least one ingredient.", field="lines")

    ids = [str(line["raw_material_id"]) for line in lines]
    if len(ids) != len(set(ids)):
        raise AppValidationError(message="Each ingredient can appear only once.", field="lines")
    materials = {
        str(m.pk): m
        for m in RawMaterial.objects.filter(pk__in=ids, company=company, branch=branch, is_active=True)
    }
    if len(materials) != len(ids):
        raise AppValidationError(message="Choose active materials from this branch.", field="lines")

    new_lines = []
    for line in lines:
        quantity = validate_quantity(value=line["quantity"], field="lines")
        if quantity <= 0:
            raise AppValidationError(message="Quantities must be more than zero.", field="lines")
        new_lines.append((materials[str(line["raw_material_id"])], quantity))

    recipe, _ = Recipe.objects.update_or_create(
        product=product,
        defaults={"company": company, "branch": branch, "yield_quantity": yield_quantity},
    )
    recipe.lines.all().delete()
    RecipeLine.objects.bulk_create(
        [RecipeLine(recipe=recipe, raw_material=m, quantity=q) for m, q in new_lines]
    )
    return recipe
