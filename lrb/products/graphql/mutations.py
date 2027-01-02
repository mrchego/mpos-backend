import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.branches.selectors.get_active_branch import get_active_branch
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error
from lrb.core.graphql.payloads import SimpleMutationPayload, to_bulk_payload
from lrb.products.graphql.inputs import (
    ActivateProductInput,
    AssignProductCategoryInput,
    BulkProductIdsInput,
    CreateProductCategoryInput,
    CreateProductInput,
    DeactivateProductInput,
    DeleteProductInput,
    ImportProductsInput,
    ProductCategoryIdInput,
    UpdateProductCategoryInput,
    UpdateProductInput,
)
from lrb.products.graphql.payloads import (
    BulkProductActionPayload,
    ImportProductsPayload,
    ProductCategoryMutationPayload,
    ProductMutationPayload,
)
from lrb.products.services.activate_product import (
    activate_product as activate_product_action,
)
from lrb.products.services.bulk_activate_products import (
    bulk_activate_products as bulk_activate_products_action,
)
from lrb.products.services.bulk_deactivate_product import (
    bulk_deactivate_product as bulk_deactivate_product_action,
)
from lrb.products.services.bulk_delete_product import (
    bulk_delete_product as bulk_delete_product_action,
)
from lrb.products.services.create_product import create_product as create_product_action
from lrb.products.services.deactivate_product import (
    deactivate_product as deactivate_product_action,
)
from lrb.products.services.delete_product import delete_product as delete_product_action
from lrb.products.services.update_product import update_product as update_product_action
from lrb.products.services.create_category import create_category
from lrb.products.services.update_category import update_category
from lrb.products.services.delete_category import delete_category
from lrb.products.services.assign_category import assign_category
from lrb.products.services.import_products import import_products as import_products_action
from lrb.products.graphql.types import ImportRowError
from lrb.authorization.selectors.user_has_permission import user_has_permission

def _scope(info):
    """(user, branch). The branch is validated server-side against the user's access."""
    current = get_current_user_or_raise(info)
    return current, get_active_branch(info, user=current)


@strawberry.type
class ProductMutation:
    @strawberry.mutation
    @require_permission("products.add_product")
    def create_product(
        self, info: strawberry.Info, input: CreateProductInput
    ) -> ProductMutationPayload:
        current, branch = _scope(info)
        try:
            product = create_product_action(
                company=current.company,
                branch=branch,
                name=input.name,
                sku=input.sku,
                price=input.price,
                is_active=input.is_active,
                barcode=input.barcode,
                tax_class=input.tax_class,
                image=input.image,
            )
            return ProductMutationPayload(success=True, product=product)
        except ApplicationError as e:
            return ProductMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("products.change_product")
    def update_product(
        self, info: strawberry.Info, input: UpdateProductInput
    ) -> ProductMutationPayload:
        current, branch = _scope(info)
        try:
            product = update_product_action(
                product_id=input.product_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
                name=input.name,
                sku=input.sku,
                price=input.price,
                is_active=input.is_active,
                barcode=input.barcode,
                tax_class=input.tax_class,
                image=input.image,
                remove_image=input.remove_image,
            )
            return ProductMutationPayload(success=True, product=product)
        except ApplicationError as e:
            return ProductMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("products.import_product")
    def import_products(
        self, info: strawberry.Info, input: ImportProductsInput
    ) -> ImportProductsPayload:
        current, branch = _scope(info)
        try:
            result = import_products_action(
                company=current.company,
                branch=branch,
                file=input.file,
                dry_run=input.dry_run,
                update_existing=input.update_existing,
                can_change=user_has_permission(user=current, codename="products.change_product"),
                can_manage_category=user_has_permission(user=current, codename="products.manage_category"),
            )
        except ApplicationError as e:
            return ImportProductsPayload(success=False, errors=[format_application_error(e)])
        return ImportProductsPayload(
            success=not result.row_errors,
            applied=result.applied,
            created=result.created,
            updated=result.updated,
            skipped=result.skipped,
            new_categories=result.new_categories,
            row_errors=[ImportRowError(line=n, message=m) for n, m in result.row_errors],
        )

    @strawberry.mutation
    @require_permission("products.delete_product")
    def delete_product(
        self, info: strawberry.Info, input: DeleteProductInput
    ) -> SimpleMutationPayload:
        current, branch = _scope(info)
        try:
            delete_product_action(
                product_id=input.product_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
            )
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return SimpleMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("products.activate_product")
    def activate_product(
        self, info: strawberry.Info, input: ActivateProductInput
    ) -> ProductMutationPayload:
        current, branch = _scope(info)
        try:
            product = activate_product_action(
                product_id=input.product_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
            )
            return ProductMutationPayload(success=True, product=product)
        except ApplicationError as e:
            return ProductMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("products.deactivate_product")
    def deactivate_product(
        self, info: strawberry.Info, input: DeactivateProductInput
    ) -> ProductMutationPayload:
        current, branch = _scope(info)
        try:
            product = deactivate_product_action(
                product_id=input.product_id,
                company_id=str(current.company_id),
                branch_id=str(branch.pk),
            )
            return ProductMutationPayload(success=True, product=product)
        except ApplicationError as e:
            return ProductMutationPayload(
                success=False, errors=[format_application_error(e)]
            )

    @strawberry.mutation
    @require_permission("products.bulk_activate_products")
    def bulk_activate_products(
        self, info: strawberry.Info, input: BulkProductIdsInput
    ) -> BulkProductActionPayload:
        current, branch = _scope(info)
        result = bulk_activate_products_action(
            product_ids=input.product_ids,
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
        )
        return to_bulk_payload(result)

    @strawberry.mutation
    @require_permission("products.bulk_deactivate_products")
    def bulk_deactivate_products(
        self, info: strawberry.Info, input: BulkProductIdsInput
    ) -> BulkProductActionPayload:
        current, branch = _scope(info)
        result = bulk_deactivate_product_action(
            product_ids=input.product_ids,
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
        )
        return to_bulk_payload(result)

    @strawberry.mutation
    @require_permission("products.bulk_delete_product")
    def bulk_delete_product(
        self, info: strawberry.Info, input: BulkProductIdsInput
    ) -> BulkProductActionPayload:
        current, branch = _scope(info)
        result = bulk_delete_product_action(
            product_ids=input.product_ids,
            company_id=str(current.company_id),
            branch_id=str(branch.pk),
        )
        return to_bulk_payload(result)

@strawberry.type
class ProductCategoryMutation:
    @strawberry.mutation
    @require_permission("products.manage_category")
    def create_product_category(
        self, info: strawberry.Info, input: CreateProductCategoryInput
    ) -> ProductCategoryMutationPayload:
        current, branch = _scope(info)
        try:
            category = create_category(company=current.company, branch=branch, name=input.name)
            return ProductCategoryMutationPayload(success=True, category=category)
        except ApplicationError as e:
            return ProductCategoryMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("products.manage_category")
    def update_product_category(
        self, info: strawberry.Info, input: UpdateProductCategoryInput
    ) -> ProductCategoryMutationPayload:
        current, branch = _scope(info)
        try:
            category = update_category(
                category_id=input.category_id, company_id=str(current.company_id),
                branch_id=str(branch.pk), name=input.name,
            )
            return ProductCategoryMutationPayload(success=True, category=category)
        except ApplicationError as e:
            return ProductCategoryMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("products.manage_category")
    def delete_product_category(
        self, info: strawberry.Info, input: ProductCategoryIdInput
    ) -> SimpleMutationPayload:
        current, branch = _scope(info)
        try:
            delete_category(
                category_id=input.category_id, company_id=str(current.company_id),
                branch_id=str(branch.pk),
            )
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return SimpleMutationPayload(success=False, errors=[format_application_error(e)])

    @strawberry.mutation
    @require_permission("products.change_product")
    def assign_product_category(
        self, info: strawberry.Info, input: AssignProductCategoryInput
    ) -> SimpleMutationPayload:
        current, branch = _scope(info)
        try:
            assign_category(
                product_ids=input.product_ids, category_id=input.category_id,
                company_id=str(current.company_id), branch_id=str(branch.pk),
            )
            return SimpleMutationPayload(success=True)
        except ApplicationError as e:
            return SimpleMutationPayload(success=False, errors=[format_application_error(e)])


