"""Build unread notification digest summaries grouped by alert category."""

from collections import Counter
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models.system import Notification


def build_notification_digest(db: Session, user_id: int) -> Dict[str, Any]:
    """Summarize unread and total notifications by category for a user."""
    all_rows = db.query(Notification).filter(Notification.user_id == user_id).all()
    unread = [n for n in all_rows if not n.is_read]
    return {
        "user_id": user_id,
        "total_notifications": len(all_rows),
        "unread_count": len(unread),
        "unread_by_category": dict(Counter(n.category for n in unread)),
    }
