from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.db.models import Q, Sum

class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=255, blank=True)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField(null=True, blank=True)
    cover_image = models.ImageField(upload_to='events/', blank=True)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='events_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    price = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal('0.00'),
                                 help_text='Leave at 0 for a free event.')
    capacity = models.PositiveIntegerField(null=True, blank=True,
                                            help_text='Maximum people. Leave empty for no limit.')
    registration_deadline = models.DateTimeField(null=True, blank=True,
                                                  help_text='Leave empty to allow registration until the event starts.')
    payment_instructions = models.TextField(blank=True,
                                             help_text='Shown to members after they register, e.g. account details.')

    @property
    def is_free(self):
         return self.price <= 0

    @property
    def price_display(self):
         if self.is_free:
             return 'Free'
         return f"{getattr(settings, 'CURRENCY_SYMBOL', '$')}{self.price:,.2f}"     # set CURRENCY_SYMBOL in settings.py

    @property
    def registered_count(self):
         return self.registrations.exclude(status=EventRegistration.Status.CANCELLED).count()

    @property
    def spots_left(self):
         """None means unlimited."""
         if self.capacity is None:
             return None
         return max(self.capacity - self.registered_count, 0)

    @property
    def registration_open(self):
         now = timezone.now()
         if not self.is_published or self.start_at < now:
             return False
         return self.registration_deadline is None or self.registration_deadline >= now

    class Meta:
        ordering = ['start_at']

    def __str__(self):
        return self.title

    @property
    def is_upcoming(self):
        return self.start_at >= timezone.now()

class EventRegistration(models.Model):
    class Status(models.TextChoices):
        FREE = 'free', 'Registered'            # free event, nothing to pay
        PENDING = 'pending', 'Payment pending'
        PAID = 'paid', 'Paid'
        WAIVED = 'waived', 'Waived'            # free pass / committee / guest
        CANCELLED = 'cancelled', 'Cancelled'

    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        TRANSFER = 'transfer', 'Bank transfer'
        OTHER = 'other', 'Other'

    event = models.ForeignKey('Event', on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='event_registrations')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)

    # price is copied here when the member registers, so changing the event price later never rewrites what they owe
    amount_due = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal('0.00'))
    amount_paid = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal('0.00'))
    payment_method = models.CharField(max_length=10, choices=Method.choices, blank=True)
    payment_reference = models.CharField(max_length=120, blank=True)

    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name='+')
    marked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(fields=['event', 'user'], name='one_registration_per_member_per_event')]

    def __str__(self):
        return f'{self.user} -> {self.event} ({self.status})'

    @property
    def is_active(self):
        return self.status != self.Status.CANCELLED

    @property
    def can_member_cancel(self):
        # once money has been recorded, an admin has to handle it (refund, transfer to someone else...)
        return self.status in (self.Status.FREE, self.Status.PENDING)
