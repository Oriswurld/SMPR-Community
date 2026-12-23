# core/membership_service.py
# The one place that turns a confirmed payment into an active membership.
# Both the webhook and the return page call mark_paid(), so it is safe to run twice.

from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from . import membership as ms
from .models import MembershipPayment


def mark_paid(payment_id, amount, currency, bachs_payment_id=''):
    """Returns (payment, activated_now)."""
    with transaction.atomic():
        pay = MembershipPayment.objects.select_for_update().select_related('user').get(pk=payment_id)
        if pay.status == 'paid':
            return pay, False

        # never trust the status alone: the money must match what we asked for
        try:
            paid_amount = Decimal(str(amount))
        except (InvalidOperation, TypeError):
            paid_amount = None
        if paid_amount != pay.amount or (currency or '').upper() != pay.currency:
            pay.status = 'failed'
            pay.note = f'Amount mismatch: expected {pay.currency} {pay.amount}, got {currency} {amount}'[:255]
            pay.save(update_fields=['status', 'note'])
            return pay, False

        profile = pay.user.profile
        today = timezone.localdate()
        expires = profile.membership_expires
        # renewing early keeps the time they have left
        start = expires if (expires and expires > today and profile.membership_status == 'active') else today
        end = ms.add_months(start, pay.months)

        pay.status = 'paid'
        pay.paid_at = timezone.now()
        pay.bachs_payment_id = bachs_payment_id or pay.bachs_payment_id
        pay.period_start, pay.period_end = start, end
        pay.save(update_fields=['status', 'paid_at', 'bachs_payment_id', 'period_start', 'period_end'])

        profile.membership_status = 'active'
        profile.membership_expires = end
        profile.save(update_fields=['membership_status', 'membership_expires'])
        return pay, True
