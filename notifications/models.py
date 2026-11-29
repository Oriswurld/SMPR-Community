from django.conf import settings
from django.db import models
from django.utils.timesince import timesince


class Notification(models.Model):
    class Kind(models.TextChoices):
        ANNOUNCEMENT = 'announcement', 'Announcement'
        EVENT = 'event', 'Event'
        POLL = 'poll', 'Poll'
        GALLERY = 'gallery', 'Gallery'
        COMMENT = 'comment', 'Comment'
        LIKE = 'like', 'Like'
        ACCOUNT = 'account', 'Account'
        MESSAGE = 'message', 'Message'

    # Small glyphs that match the icons already used in the sidebar
    GLYPHS = {
        'announcement': '✳', 'event': '▦', 'poll': '◈', 'gallery': '▧',
        'comment': '◉', 'like': '♥', 'account': '✦', 'message': '✉',
    }

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.ANNOUNCEMENT)
    title = models.CharField(max_length=140)
    body = models.CharField(max_length=255, blank=True)
    url = models.CharField(max_length=300, blank=True, help_text='Where the notification takes the member (a site path).')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['recipient', 'is_read', '-created_at'])]

    def __str__(self):
        return f'{self.recipient} - {self.title}'

    @property
    def glyph(self):
        return self.GLYPHS.get(self.kind, '✳')

    @property
    def ago(self):
        text = timesince(self.created_at).split(',')[0]   # "2 hours, 5 minutes" -> "2 hours"
        return 'Just now' if text.startswith('0 ') else f'{text} ago'

    def as_dict(self):
        from django.urls import reverse
        return {
            'id': self.pk, 'kind': self.kind, 'glyph': self.glyph, 'title': self.title,
            'body': self.body, 'ago': self.ago, 'unread': not self.is_read,
            'href': reverse('notifications:open', args=[self.pk]),
        }