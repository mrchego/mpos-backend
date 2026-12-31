from datetime import datetime
from decimal import Decimal
from typing import List

import strawberry


@strawberry.type
class TransferDestinationType:
    id: strawberry.ID
    name: str


@strawberry.type
class StockTransferLineType:
    name: str
    unit: str
    quantity: Decimal


@strawberry.type
class StockTransferType:
    id: strawberry.ID
    from_branch: str
    to_branch: str
    note: str
    created_at: datetime
    lines: List[StockTransferLineType]

    @classmethod
    def from_model(cls, t):
        return cls(
            id=t.pk,
            from_branch=t.from_branch.name,
            to_branch=t.to_branch.name,
            note=t.note,
            created_at=t.created_at,
            lines=[
                StockTransferLineType(
                    name=line.source_material.name,
                    unit=line.source_material.unit,
                    quantity=line.quantity,
                )
                for line in t.lines.all()
            ],
        )
