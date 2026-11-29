from django.shortcuts import render
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from notifications.services import notify_many
from .models import Event, EventRegistration


def events_page(request):
    now = timezone.now()
    published = Event.objects.filter(is_published=True)

    upcoming_events = published.filter(start_at__gte=now).order_by('start_at')
    past_events = published.filter(start_at__lt=now).order_by('-start_at')

    template = (
        'core/dashboard_events.html'
        if request.user.is_authenticated
        else 'events/events.html'
    )

    return render(request, template, {
        'upcoming_events': upcoming_events,
        'past_events': past_events,
    })


def _back(request, fallback='events'):
    nxt = request.POST.get('next', '')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(fallback)


@login_required
@require_POST
def event_register(request, pk):
    S = EventRegistration.Status
    with transaction.atomic():
        # lock the event row so two people can't take the last spot at the same moment
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk, is_published=True)

        if not event.registration_open:
            messages.error(request, 'Registration for this event is closed.', extra_tags='events')
            return _back(request)

        reg = EventRegistration.objects.filter(event=event, user=request.user).first()
        if reg and reg.is_active:
            messages.info(request, "You're already registered for this event.", extra_tags='events')
            return _back(request)

        if event.spots_left == 0:
            messages.error(request, 'Sorry, this event is full.', extra_tags='events')
            return _back(request)

        fields = dict(status=S.FREE if event.is_free else S.PENDING, amount_due=event.price,
                      amount_paid=0, payment_method='', payment_reference='',
                      marked_by=None, marked_at=None, cancelled_at=None)
        if reg:                                   # came back after cancelling
            for k, v in fields.items():
                setattr(reg, k, v)
            reg.save()
        else:
            reg = EventRegistration.objects.create(event=event, user=request.user, **fields)

    # tell the admin team (is_staff is used here; change the filter if you identify admins differently)
    admins = get_user_model().objects.filter(is_active=True, is_staff=True)
    notify_many(admins, 'event', f'{request.user.username} registered for {event.title}',
                body='Payment pending' if not event.is_free else '',
                url=reverse('dashboard:event_attendees', args=[event.pk]), actor=request.user)

    if event.is_free:
        messages.success(request, f"You're registered for {event.title}.", extra_tags='events')
    else:
        messages.success(request, f"You're registered for {event.title}. Your spot is confirmed once payment is received.", extra_tags='events')
    return _back(request)


@login_required
@require_POST
def event_cancel(request, pk):
    reg = get_object_or_404(EventRegistration, event_id=pk, user=request.user)
    if not reg.is_active:
        return _back(request)
    if not reg.can_member_cancel:
        messages.error(request, 'Your payment has been recorded, so please message the SMPR admins to cancel.', extra_tags='events')
        return _back(request)
    reg.status = EventRegistration.Status.CANCELLED
    reg.cancelled_at = timezone.now()
    reg.save(update_fields=['status', 'cancelled_at'])
    messages.success(request, 'Your registration has been cancelled.', extra_tags='events')
    return _back(request)