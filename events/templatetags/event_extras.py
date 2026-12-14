# events/templatetags/event_extras.py   (also create an empty events/templatetags/__init__.py)
from django import template
from django.utils import timezone

from ..models import Event

register = template.Library()


@register.simple_tag
def my_registration(event, user):
    """{% my_registration event request.user as reg %}  ->  the member's registration or None."""
    if not user.is_authenticated:
        return None
    return event.registrations.filter(user=user).first()


@register.simple_tag
def my_registration(event, user):
    """{% my_registration event request.user as reg %}  ->  the member's registration or None."""
    if not user.is_authenticated:
        return None
    return event.registrations.filter(user=user).first()


@register.simple_tag
def upcoming_events(limit=3):
    """{% upcoming_events 3 as upcoming %}  ->  the next published events, soonest first."""
    return list(
        Event.objects.filter(is_published=True, start_at__gte=timezone.now())
        .order_by('start_at')[:int(limit)]
    )


@register.simple_tag
def my_event_count(user):
    """{% my_event_count user as n %}  ->  how many events the member is registered for."""
    if not user.is_authenticated:
        return 0
    return user.event_registrations.exclude(status='cancelled').count()