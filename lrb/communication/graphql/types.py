from datetime import datetime
from typing import List, Optional

import strawberry

from lrb.core.graphql.errors import MutationError


@strawberry.type
class MessageType:
    id: strawberry.ID
    phone: str
    recipient: str
    body: str
    status: str
    error: str
    created_at: datetime


@strawberry.type
class MessagePageType:
    items: List[MessageType]
    total_count: int


@strawberry.type
class MessageTemplateType:
    id: strawberry.ID
    name: str
    body: str


@strawberry.type
class CommunicationPayload:
    success: bool
    recipients: int = 0
    errors: Optional[List[MutationError]] = None


@strawberry.input
class SendSmsInput:
    body: str
    audience: str
    batch_id: strawberry.ID
    phone: str = ""


@strawberry.input
class TemplateInput:
    name: str
    body: str
    template_id: Optional[strawberry.ID] = None
    is_active: bool = True
