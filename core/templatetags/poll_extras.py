from django import template
from ..models import Poll

register = template.Library()


@register.simple_tag
def published_winners(limit=3):
    polls = Poll.objects.filter(results_published=True).order_by('-updated_at')[:limit]
    return [{'poll': p, **p.winner_info()} for p in polls if p.has_ended]