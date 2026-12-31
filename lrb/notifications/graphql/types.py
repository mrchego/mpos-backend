from datetime import datetime
from typing import List

import strawberry


@strawberry.type
class NotificationType:
    id: strawberry.ID
    title: str
    body: str
    href: str
    is_read: bool
    created_at: datetime


@strawberry.type
class NotificationPageType:
    items: List[NotificationType]
    total_count: int
    unread_count: int
