from decimal import Decimal
from typing import List

import strawberry


@strawberry.input
class TransferLineInput:
    raw_material_id: strawberry.ID
    quantity: Decimal


@strawberry.input
class CreateStockTransferInput:
    to_branch_id: strawberry.ID
    lines: List[TransferLineInput]
    note: str = ""
