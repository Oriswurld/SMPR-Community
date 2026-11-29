"""Use these from anywhere in the project to send a notification.

    from notifications.services import notify, notify_all

    notify(post.author, 'comment', 'New comment on your post', body=comment.content[:120],
           url='/community/', actor=comment.author)

    notify_all('announcement', 'Annual meetup moved to Saturday', url='/events/', actor=request.user)
"""
from django.contrib.auth import get_user_model

from .models import Notification


def notify(user, kind, title, body='', url='', actor=None, dedupe=False):
    """One notification for one member. Never notifies someone about their own action.

    dedupe=True skips it when the same unread notification is already waiting
    (stops like / unlike / like again from piling up).
    """
    if user is None or (actor is not None and actor.pk == user.pk):
        return None
    if dedupe and Notification.objects.filter(
            recipient=user, actor=actor, kind=kind, title=title[:140], is_read=False).exists():
        return None
    return Notification.objects.create(
        recipient=user, actor=actor, kind=kind, title=title[:140], body=body[:255], url=url[:300],
    )


def notify_many(users, kind, title, body='', url='', actor=None):
    rows = [
        Notification(recipient=u, actor=actor, kind=kind, title=title[:140], body=body[:255], url=url[:300])
        for u in users if actor is None or u.pk != actor.pk
    ]
    return Notification.objects.bulk_create(rows, batch_size=500)


def notify_all(kind, title, body='', url='', actor=None):
    """Everyone with an active account (except the person who triggered it)."""
    users = get_user_model().objects.filter(is_active=True)
    return notify_many(users, kind, title, body=body, url=url, actor=actor)