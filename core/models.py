from django.conf import settings
from django.db import models
from django.utils import timezone

class CommunityAnnouncement(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField()

    is_pinned = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']
        verbose_name = 'Community Announcement'
        verbose_name_plural = 'Community Announcements'

    def __str__(self):
        return self.title


class CommunityPost(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_posts'
    )

    content = models.TextField(max_length=2000)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Community Post'
        verbose_name_plural = 'Community Posts'

    def __str__(self):
        return f'{self.author.username} - {self.created_at:%Y-%m-%d}'


class CommunityPostLike(models.Model):
    post = models.ForeignKey(
        'core.CommunityPost',
        on_delete=models.CASCADE,
        related_name='likes'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_post_likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['post', 'user'],
                name='unique_community_post_like'
            )
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} liked a post'


class CommunityComment(models.Model):
    post = models.ForeignKey(
        'core.CommunityPost',
        on_delete=models.CASCADE,
        related_name='comments'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_comments'
    )
    content = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Community Comment'
        verbose_name_plural = 'Community Comments'

    def __str__(self):
        return f'{self.author.username} commented on a post'


class UserProfile(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACTIVE = 'active', 'Active'
        EXPIRED = 'expired', 'Expired'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    instagram_handles = models.TextField(blank=True)

    # Profile photo support (optional)
    avatar = models.ImageField(upload_to='profile_photos/', blank=True, null=True)

    # Membership management
    membership_status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE
    )
    membership_expires = models.DateField(null=True, blank=True)

    # Suspension info (the actual block is user.is_active = False)
    suspension_reason = models.TextField(blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f'Profile of {self.user.username}'

    @property
    def instagram_list(self):
        return [h for h in self.instagram_handles.split(',') if h]


# ---------------- Polls ----------------
class Poll(models.Model):
    question = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(
        default=True,
        help_text='Members can vote only while active.'
    )
    allow_multiple = models.BooleanField(default=False)
    closes_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name='polls_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.question

    @property
    def is_open(self):
        return self.is_active and (self.closes_at is None or self.closes_at > timezone.now())
    
    accepts_nominations = models.BooleanField(
        default=False,
        help_text='Members can nominate options. Admins approve them before they appear.',
    )
    results_published = models.BooleanField(
        default=False,
        help_text='Members see the results only after voting has closed AND this is on. Admins always see results.',
    )

    def save(self, *args, **kwargs):
        was_published = (
            self.pk is not None
            and Poll.objects.filter(pk=self.pk, results_published=True).exists()
        )
        super().save(*args, **kwargs)
        # first time results go public, optionally tell the community
        if self.results_published and not was_published and getattr(self, '_announce_results', False):
            CommunityAnnouncement.objects.create(
                title=f'Results are in: {self.question}'[:200],
                message='The results are now live on the Polls page. Go and see how it turned out.',
                is_pinned=True,
                is_published=True,
            )

    @property
    def has_ended(self):
        """True once voting is over: closed by an admin, or the closing time has passed."""
        return (not self.is_active) or (self.closes_at is not None and self.closes_at <= timezone.now())

class PollOption(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name='options'
    )
    text = models.CharField(max_length=200)

    def __str__(self):
        return self.text


class PollVote(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name='votes'
    )
    option = models.ForeignKey(
        PollOption,
        on_delete=models.CASCADE,
        related_name='votes'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='poll_votes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['option', 'user'],
                name='unique_vote_per_option'
            )
        ]

    def __str__(self):
        return f'{self.user.username} voted on {self.poll}'


def nominee_key(name):
    return ' '.join(name.lower().split())


class Nomination(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='nominations')
    nominee = models.CharField(max_length=200)                       # name as displayed
    nominee_key = models.CharField(max_length=200, db_index=True, editable=False, default='')
    reason = models.TextField(max_length=500, blank=True)
    nominated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='nominations')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    # many nominations can point to the one option they produced
    option = models.ForeignKey(PollOption, null=True, blank=True, on_delete=models.SET_NULL, related_name='nominations')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['poll', 'nominee_key', 'nominated_by'],
                                    name='one_nomination_per_user_per_name'),
        ]

    def save(self, *args, **kwargs):
        self.nominee_key = nominee_key(self.nominee)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nominee} ({self.poll_id})'