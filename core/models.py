from django.conf import settings
from django.db import models
from django.utils import timezone
from django.db.models import Count, Q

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
                message=f'{self.winner_text()} See the full results on the Polls page.',
                is_pinned=True,
                is_published=True,
            )


    @property
    def has_ended(self):
        """True once voting is over: closed by an admin, or the closing time has passed."""
        return (not self.is_active) or (self.closes_at is not None and self.closes_at <= timezone.now())

    def winner_info(self):
        rows = list(self.options.annotate(n=Count('votes')).order_by('-n', 'id'))
        total = sum(r.n for r in rows)
        top = rows[0].n if rows else 0
        names = [r.text for r in rows if r.n == top] if top else []
        return {
            'names': names,
            'votes': top,
            'total': total,
            'percent': round(top * 100 / total) if total else 0,
            'is_tie': len(names) > 1,
            'no_votes': not top,
        }

    def winner_text(self):
        w = self.winner_info()
        if w['no_votes']:
            return 'No votes were cast.'
        s = '' if w['votes'] == 1 else 's'
        if w['is_tie']:
            return f"It's a tie between {', '.join(w['names'])}, with {w['votes']} vote{s} each."
        return f"{w['names'][0]} won with {w['votes']} vote{s} ({w['percent']}%)."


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



class MembershipPayment(models.Model):
    STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='membership_payments')
    plan = models.CharField(max_length=20)            # rookie / elite
    period = models.CharField(max_length=10)          # m1 / m3 / m12
    months = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    status = models.CharField(max_length=10, choices=STATUS, default='pending', db_index=True)
    reference = models.CharField(max_length=64, unique=True)
    checkout_id = models.CharField(max_length=80, blank=True, db_index=True)
    bachs_payment_id = models.CharField(max_length=80, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} · {self.plan}/{self.period} · {self.get_status_display()}'

    @property
    def plan_name(self):
        return self.plan.title()
