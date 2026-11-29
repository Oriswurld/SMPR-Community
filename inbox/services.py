"""Everything that creates or reads messages goes through here."""
from django.contrib.auth import get_user_model
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from .models import Conversation, Message

MAX_OPEN_PER_MEMBER = 5   # stops one person flooding the admins


def is_admin(user):
    """Who counts as an admin. Swap for your own is_dashboard_admin if you prefer."""
    return bool(user.is_authenticated and user.is_active and (user.is_staff or user.is_superuser))


def _name(user):
    return (user.get_full_name() or user.username) if user else 'Someone'


# ---------- notifications (uses your notifications app if it is installed) ----------

def _notify_once(users, title, body, url, actor):
    try:
        from notifications.models import Notification
        from notifications.services import notify
    except ImportError:
        return
    for u in users:
        if actor is not None and u.pk == actor.pk:
            continue
        # one waiting notification per conversation is enough
        if Notification.objects.filter(recipient=u, url=url, is_read=False).exists():
            continue
        notify(u, 'message', title, body=body, url=url, actor=actor)


def admin_users():
    return get_user_model().objects.filter(is_active=True).filter(Q(is_staff=True) | Q(is_superuser=True))


# ---------- writing ----------

def add_message(conversation, sender, body):
    msg = Message.objects.create(conversation=conversation, sender=sender, body=body)
    conversation.updated_at = msg.created_at
    from_member = sender.pk == conversation.member_id
    if from_member and conversation.status == Conversation.Status.CLOSED:
        conversation.status = Conversation.Status.OPEN          # a reply reopens it
    conversation.save(update_fields=['updated_at', 'status'])

    if from_member:
        _notify_once(admin_users(), f'New message from {_name(sender)}', conversation.subject,
                     reverse('inbox_admin:thread', args=[conversation.pk]), sender)
    else:
        _notify_once([conversation.member], 'The SMPR team replied', conversation.subject,
                     reverse('inbox:thread', args=[conversation.pk]), sender)
    return msg


def start_conversation(member, subject, category, body):
    conversation = Conversation.objects.create(member=member, subject=subject, category=category)
    add_message(conversation, member, body)
    return conversation


def open_count(member):
    return Conversation.objects.filter(member=member, status=Conversation.Status.OPEN).count()


# ---------- reading ----------

def mark_read(conversation, viewer):
    """The viewer opened the thread, so whatever the other side wrote is now read."""
    unread = conversation.messages.filter(read_at__isnull=True)
    if viewer.pk == conversation.member_id:
        unread = unread.exclude(sender=conversation.member)
    else:
        unread = unread.filter(sender=conversation.member)
    unread.update(read_at=timezone.now())


def unread_count(user):
    if not user.is_authenticated:
        return 0
    if is_admin(user):
        return Message.objects.filter(
            read_at__isnull=True, sender=F('conversation__member'),
            conversation__status=Conversation.Status.OPEN,
        ).count()
    return Message.objects.filter(conversation__member=user, read_at__isnull=True).exclude(sender=user).count()
