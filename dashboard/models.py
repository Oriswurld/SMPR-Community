from django.conf import settings
from django.db import models


class AdminActionLog(models.Model):
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name='admin_actions'
    )
    action = models.CharField(max_length=255)
    target = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.admin} - {self.action}'


def log_action(admin, action, target=''):
    AdminActionLog.objects.create(
        admin=admin,
        action=action,
        target=str(target)[:255]
    )