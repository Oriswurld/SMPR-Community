from django.conf import settings
from django.db import models
from django.utils import timezone


class Conversation(models.Model):
    """One private thread between a member and the admin team."""

    class Category(models.TextChoices):
        QUESTION = 'question', 'Question'
        PROBLEM = 'problem', 'Report a problem'
        FEEDBACK = 'feedback', 'Feedback'
        MEMBERSHIP = 'membership', 'Membership'
        OTHER = 'other', 'Something else'

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        CLOSED = 'closed', 'Closed'

    GLYPHS = {'question': '?', 'problem': '!', 'feedback': '✦', 'membership': '◈', 'other': '✉'}

    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='inbox_conversations')
    subject = models.CharField(max_length=120)
    category = models.CharField(max_length=12, choices=Category.choices, default=Category.QUESTION)
    status = models.CharField(max_length=6, choices=Status.choices, default=Status.OPEN)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='inbox_assigned')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(default=timezone.now, db_index=True)   # time of the latest message

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.subject} ({self.member})'

    @property
    def glyph(self):
        return self.GLYPHS.get(self.category, '✉')

    @property
    def is_open(self):
        return self.status == self.Status.OPEN


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='+')
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)    # when the *other side* opened it

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.body[:40]

    @property
    def from_member(self):
        return self.sender_id == self.conversation.member_id
