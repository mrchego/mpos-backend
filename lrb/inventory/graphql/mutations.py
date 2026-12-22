import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.authorization.selectors.user_has_permission import user_has_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import AppPermissionDeniedError, ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.core.graphql.payloads import SimpleMutationPayload
from lrb.inventory.graphql.inputs import (
    AdjustStockInput,
    CategoryIdInput,
    CreateRawMaterialCategoryInput,
    CreateRawMaterialInput,
    RawMaterialIdInput,
    ReverseMovementInput,
    UpdateRawMaterialCategoryInput,
    UpdateRawMaterialInput,
)
from lrb.inventory.graphql.payloads import (
    RawMaterialCategoryMutationPayload,
    RawMaterialMutationPayload,
    StockMovementMutationPayload,
)
from lrb.inventory.services.adjust_raw_material_stock import adjust_raw_material_stock
from lrb.inventory.services.create_raw_material import create_raw_material
from lrb.inventory.services.create_raw_material_category import create_raw_material_category
from lrb.inventory.services.delete_raw_material import delete_raw_material
from lrb.inventory.services.delete_raw_material_category import delete_raw_material_category
from lrb.inventory.services.reverse_stock_movement import reverse_stock_movement
from lrb.inventory.services.update_raw_material import update_raw_material
from lrb.inventory.services.update_raw_material_category import update_raw_material_category


def _scope(info):
    """(user, branch). The branch is validated server-side against the user's access."""
    current = get_current_user_or_raise(info)
    return current, get_active_branch(info, user=current)


@strawberry.type
class InventoryMutation:
    @strawberry.mutation
    @require_permission("inventory.add_rawmaterial")
    def create_raw_material(
        self, info: strawberry.Info, input: CreateRawMaterialInput
    ) -> RawMaterialMutationPayload:
        current, branch = _scope(info)
        try:
            # Opening stock is a stock change, so it needs the stock permission too: adding
            # a material must not be a back door around inventory.adjust_stock.
            if input.opening_quantity and not user_has_permission(
                user=current, codename="inventory.adjust_stock"
            ):
                raise AppPermissionDeniedError("Missing permission: inventory.adjust_stock")
            raw_material = create_raw_material(
                company=current.company,
                branch=branch,
                name=input.name,
                code=input.code,
                unit=input.unit,
                category_id=input.category_id,
                buying_price=input.buying_price,
                reorder_level=input.reorder_level,
                opening_quantity=input.opening_quantity,
                opening_cost=input.opening_cost,
                is_active=input.is_active,
                user=current,
            )
            return RawMaterialMutationPayload(success=True, raw_material=raw_material)
        except ApplicationError as e:
            return RawMaterialMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("inventory.change_rawmaterial")
    def update_raw_material(
        self, info: strawberry.Info, input: UpdateRawMaterialInput
    ) -> RawMaterialMutationPayload:
        current, branch = _scope(info)
        try:
            raw_material = update_raw_material(
                raw_material_id=input.raw_material_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
                name=input.name,
                code=input.code,
                unit=input.unit,
                category_id=input.category_id,
                clear_category=input.clear_category,
                buying_price=input.buying_price,
                reorder_level=input.reorder_level,
                is_active=input.is_active,
            )
            return RawMaterialMutationPayload(success=True, raw_material=raw_material)
        except ApplicationError as e:
            return RawMaterialMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("inventory.delete_rawmaterial")
    def delete_raw_material(
        self, info: strawberry.Info, input: RawMaterialIdInput
    ) -> SimpleMutationPayload:
        current, branch = _scope(info)
        try:
            delete_raw_material(
                raw_material_id=input.raw_material_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
            )
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return SimpleMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("inventory.manage_categories")
    def create_raw_material_category(
        self, info: strawberry.Info, input: CreateRawMaterialCategoryInput
    ) -> RawMaterialCategoryMutationPayload:
        current, _branch = _scope(info)
        try:
            category = create_raw_material_category(
                company=current.company, name=input.name, description=input.description
            )
            return RawMaterialCategoryMutationPayload(success=True, category=category)
        except ApplicationError as e:
            return RawMaterialCategoryMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("inventory.manage_categories")
    def update_raw_material_category(
        self, info: strawberry.Info, input: UpdateRawMaterialCategoryInput
    ) -> RawMaterialCategoryMutationPayload:
        current, _branch = _scope(info)
        try:
            category = update_raw_material_category(
                category_id=input.category_id,
                company_id=str(current.company_id),
                name=input.name,
                description=input.description,
            )
            return RawMaterialCategoryMutationPayload(success=True, category=category)
        except ApplicationError as e:
            return RawMaterialCategoryMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("inventory.manage_categories")
    def delete_raw_material_category(
        self, info: strawberry.Info, input: CategoryIdInput
    ) -> SimpleMutationPayload:
        current, _branch = _scope(info)
        try:
            delete_raw_material_category(
                category_id=input.category_id, company_id=str(current.company_id)
            )
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return SimpleMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("inventory.adjust_stock")
    def adjust_stock(
        self, info: strawberry.Info, input: AdjustStockInput
    ) -> StockMovementMutationPayload:
        current, branch = _scope(info)
        try:
            # Wastage has its own permission: a till operator may log a spill without being
            # allowed to quietly subtract stock.
            if input.kind.value == "wastage" and not user_has_permission(
                user=current, codename="inventory.record_wastage"
            ):
                raise AppPermissionDeniedError("Missing permission: inventory.record_wastage")
            movement = adjust_raw_material_stock(
                raw_material_id=input.raw_material_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
                kind=input.kind,
                quantity=input.quantity,
                note=input.note,
                unit_cost=input.unit_cost,
                occurred_at=input.occurred_at,
                user=current,
            )
            return StockMovementMutationPayload(success=True, movement=movement)
        except ApplicationError as e:
            return StockMovementMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("inventory.reverse_movement")
    def reverse_stock_movement(
        self, info: strawberry.Info, input: ReverseMovementInput
    ) -> StockMovementMutationPayload:
        current, branch = _scope(info)
        try:
            movement = reverse_stock_movement(
                movement_id=input.movement_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
                note=input.note,
                user=current,
            )
            return StockMovementMutationPayload(success=True, movement=movement)
        except ApplicationError as e:
            return StockMovementMutationPayload(success=False, errors=[format_application_error(e)])
