from decimal import Decimal
from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError
from lrb.recipes.costing import cost_per_portion, portions_available, unit_cost_of


@strawberry.type
class RecipeLineType:
    raw_material_id: strawberry.ID
    name: str
    unit: str
    quantity: Decimal
    unit_cost: Decimal


@strawberry.type
class RecipeType:
    id: strawberry.ID
    product_id: strawberry.ID
    product_name: str
    price: Decimal
    yield_quantity: Decimal
    cost_per_portion: Decimal
    portions_available: int
    lines: List[RecipeLineType]

    @classmethod
    def from_model(cls, r):
        return cls(
            id=r.pk, product_id=r.product_id, product_name=r.product.name, price=r.product.price,
            yield_quantity=r.yield_quantity, cost_per_portion=cost_per_portion(r),
            portions_available=portions_available(r),
            lines=[
                RecipeLineType(
                    raw_material_id=l.raw_material_id, name=l.raw_material.name,
                    unit=l.raw_material.stock_item.unit, quantity=l.quantity,
                    unit_cost=unit_cost_of(l.raw_material),
                )
                for l in r.lines.all()
            ],
        )


@strawberry.type
class RecipeConnection:
    items: List[RecipeType]
    total_count: int


@strawberry.type
class RecipeMutationPayload:
    success: bool
    errors: Optional[List[MutationError]] = None


@strawberry.input
class RecipeLineInput:
    raw_material_id: strawberry.ID
    quantity: Decimal


@strawberry.input
class SaveRecipeInput:
    product_id: strawberry.ID
    yield_quantity: Decimal
    lines: List[RecipeLineInput]
