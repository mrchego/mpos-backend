from decimal import Decimal
from typing import List, Optional

import strawberry
from strawberry.file_uploads import Upload


@strawberry.input
class CreateProductInput:
    name: str
    sku:str
    price: Decimal
    is_active: bool = True
    barcode: str = ""
    tax_class: str = "standard"
    image: Optional[Upload] = None


@strawberry.input
class UpdateProductInput:
    product_id: strawberry.ID
    name: Optional[str] = None
    sku: Optional[str] = None
    price: Optional[Decimal] = None
    is_active: Optional[bool] = None
    barcode: Optional[str] = None
    tax_class: Optional[str] = None
    image: Optional[Upload] = None
    remove_image: bool = False

@strawberry.input
class DeleteProductInput:
    product_id: strawberry.ID

@strawberry.input
class ProductIdInput:
    product_id: strawberry.ID

@strawberry.input
class ActivateProductInput:
    product_id: strawberry.ID

@strawberry.input
class DeactivateProductInput:
    product_id: strawberry.ID

@strawberry.input
class  BulkProductIdsInput:
    product_ids: List[strawberry.ID]

@strawberry.input
class CreateProductCategoryInput:
    name: str

@strawberry.input
class UpdateProductCategoryInput:
    category_id: strawberry.ID
    name: str

@strawberry.input
class ProductCategoryIdInput:
    category_id: strawberry.ID

@strawberry.input
class AssignProductCategoryInput:
    product_ids: List[strawberry.ID]
    category_id: Optional[strawberry.ID] = None

@strawberry.input
class ImportProductsInput:
    file: Upload
    dry_run: bool = True  # preview unless the client explicitly asks to write
    update_existing: bool = False
