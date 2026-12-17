"""Unit test for notification digest service."""


def test_build_notification_digest(db_session):
    from app.models.system import Notification
    from app.models.user import User
    from app.services.notification_digest_service import build_notification_digest

    u = db_session.query(User).filter(User.username == "test_qa").first()
    db_session.add(Notification(user_id=u.id, category="test_failure", title="Run failed", message="1 failure", is_read=False))
    db_session.add(Notification(user_id=u.id, category="bug_assigned", title="Bug #1", message="Assigned", is_read=True))
    db_session.commit()

    digest = build_notification_digest(db_session, u.id)
    assert digest["unread_count"] >= 1
    assert digest["unread_by_category"].get("test_failure", 0) >= 1
