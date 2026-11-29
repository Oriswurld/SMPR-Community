"""Automatic notifications for SMPR.

What sends what:
  CommunityAnnouncement published  -> everyone
  CommunityPost created            -> everyone (switch off with NOTIFY_ALL_ON_NEW_POST = False)
  CommunityPostLike created        -> the post's author
  CommunityComment created         -> the post's author + everyone else who has commented on that post
  Poll opened                      -> everyone
  Event published                  -> everyone (only if you have an Event model)
  Nomination approved / rejected   -> the member who nominated
"""
from django.apps import apps
from django.db.models.signals import post_save, pre_save
from django.urls import reverse

from core.models import (
    CommunityAnnouncement, CommunityComment, CommunityPost, CommunityPostLike, Nomination, Poll,
)

from .services import notify, notify_all, notify_many

NOTIFY_ALL_ON_NEW_POST = True

Event = next((m for m in apps.get_models() if m.__name__ == 'Event'), None)


def _url(name, fallback='/'):
    try:
        return reverse(name)
    except Exception:
        return fallback


def _name(user):
    return user.get_full_name() or user.username if user else 'Someone'


def _is_live(obj):
    if hasattr(obj, 'is_published'):
        return bool(obj.is_published)
    if hasattr(obj, 'is_active'):
        return bool(obj.is_active)
    return True


def _remember_live(sender, instance, **kwargs):
    """Remember whether it was already live, so editing it later doesn't notify again."""
    old = sender.objects.filter(pk=instance.pk).first() if instance.pk else None
    instance._was_live = bool(old and _is_live(old))


def _just_went_live(instance):
    return _is_live(instance) and not getattr(instance, '_was_live', False)


# ---------- announcements, polls, events ----------

def announcement_published(sender, instance, **kwargs):
    if _just_went_live(instance):
        notify_all('announcement', instance.title, body=instance.message[:150], url=_url('community', '/community/'))


def poll_opened(sender, instance, **kwargs):
    if _just_went_live(instance):
        notify_all('poll', 'A new poll is open', body=instance.question,
                   url=_url('polls', '/polls/'), actor=instance.created_by)


def event_published(sender, instance, **kwargs):
    if _just_went_live(instance):
        title = getattr(instance, 'title', None) or getattr(instance, 'name', None) or 'a new event'
        when = getattr(instance, 'date', None)
        try:
            body = f'{when:%a, %b %d}' if when else ''
        except (TypeError, ValueError):
            body = ''
        notify_all('event', f'New event: {title}', body=body, url=_url('events', '/events/'))


# ---------- community ----------

def post_created(sender, instance, created, **kwargs):
    if created and NOTIFY_ALL_ON_NEW_POST:
        notify_all('comment', f'{_name(instance.author)} shared a new post',
                   body=instance.content[:120], url=_url('community', '/community/'), actor=instance.author)


def post_liked(sender, instance, created, **kwargs):
    if created:
        notify(instance.post.author, 'like', f'{_name(instance.user)} liked your post',
               body=instance.post.content[:100], url=_url('community', '/community/'),
               actor=instance.user, dedupe=True)


def comment_added(sender, instance, created, **kwargs):
    if not created:
        return
    post, who = instance.post, instance.author
    url = _url('community', '/community/')
    body = instance.content[:120]

    # 1. the person who wrote the post
    notify(post.author, 'comment', f'{_name(who)} commented on your post', body=body, url=url, actor=who)

    # 2. everyone else who has joined the conversation (commented on it before)
    User = post.author.__class__
    joined = User.objects.filter(
        community_comments__post=post, is_active=True,
    ).exclude(pk__in=[who.pk, post.author_id]).distinct()
    notify_many(joined, 'comment', f'{_name(who)} also commented in a conversation you joined',
                body=body, url=url, actor=who)


# ---------- nominations ----------

def _remember_status(sender, instance, **kwargs):
    old = sender.objects.filter(pk=instance.pk).first() if instance.pk else None
    instance._old_status = old.status if old else None


def nomination_reviewed(sender, instance, created, **kwargs):
    old = getattr(instance, '_old_status', None)
    if created or old == instance.status or instance.status == 'pending':
        return
    if instance.status == 'approved':
        notify(instance.nominated_by, 'poll', f'Your nomination of {instance.nominee} was approved',
               body=instance.poll.question, url=_url('polls', '/polls/'), actor=instance.reviewed_by)
    elif instance.status == 'rejected':
        notify(instance.nominated_by, 'poll', f'Your nomination of {instance.nominee} was not approved',
               body=instance.poll.question, url=_url('polls', '/polls/'), actor=instance.reviewed_by)


# ---------- wiring ----------

def _connect(signal, handler, model, uid):
    signal.connect(handler, sender=model, dispatch_uid=uid)


for _m in (CommunityAnnouncement, Poll, Event):
    if _m is not None:
        _connect(pre_save, _remember_live, _m, f'nt_live_{_m.__name__}')

_connect(post_save, announcement_published, CommunityAnnouncement, 'nt_announcement')
_connect(post_save, poll_opened, Poll, 'nt_poll')
if Event is not None:
    _connect(post_save, event_published, Event, 'nt_event')
_connect(post_save, post_created, CommunityPost, 'nt_post')
_connect(post_save, post_liked, CommunityPostLike, 'nt_like')
_connect(post_save, comment_added, CommunityComment, 'nt_comment')
_connect(pre_save, _remember_status, Nomination, 'nt_nom_pre')
_connect(post_save, nomination_reviewed, Nomination, 'nt_nom_post')