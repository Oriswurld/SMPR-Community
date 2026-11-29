# events/templatetags/event_extras.py   (also create an empty events/templatetags/__init__.py)
from django import template

register = template.Library()


@register.simple_tag
def my_registration(event, user):
    """{% my_registration event request.user as reg %}  ->  the member's registration or None."""
    if not user.is_authenticated:
        return None
    return event.registrations.filter(user=user).first()
