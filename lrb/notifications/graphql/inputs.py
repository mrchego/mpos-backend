from typing import Optional

import strawberry


@strawberry.input
class MarkReadInput:
    notification_id: Optional[strawberry.ID] = None
