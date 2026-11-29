import os
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils.text import slugify

IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
VIDEO_EXT = {'.mp4', '.webm', '.mov'}


def validate_media(f):
    ext = os.path.splitext(f.name)[1].lower()
    if ext not in IMAGE_EXT | VIDEO_EXT:
        raise ValidationError('Unsupported file type. Use jpg, png, gif, webp, mp4, webm or mov.')


class Category(models.Model):
    # A small fixed palette keeps the gallery looking tidy
    COLOR_CHOICES = [
        ('#7C69F5', 'Purple'),
        ('#D4FF4F', 'Lime'),
        ('#F59E0B', 'Amber'),
        ('#EF4444', 'Red'),
        ('#10B981', 'Green'),
        ('#0EA5E9', 'Blue'),
        ('#EC4899', 'Pink'),
        ('#1E1F2B', 'Ink'),
    ]

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    color = models.CharField(max_length=7, choices=COLOR_CHOICES, default='#7C69F5')   # NEW

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Album(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    # NEW: optional hand-picked cover. If empty, the newest photo in the album is used.
    cover = models.ForeignKey(
        'MediaItem', null=True, blank=True, on_delete=models.SET_NULL, related_name='+'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def cover_item(self):
        """The photo to show on the album card (picked cover, else newest photo)."""
        if self.cover_id:
            return self.cover
        return self.items.filter(media_type=MediaItem.IMAGE).first()

    def __str__(self):
        return self.title


class MediaItem(models.Model):
    IMAGE, VIDEO = 'image', 'video'
    MEDIA_TYPES = [(IMAGE, 'Image'), (VIDEO, 'Video')]

    file = models.FileField(upload_to='gallery/%Y/%m/', validators=[validate_media])
    media_type = models.CharField(max_length=5, choices=MEDIA_TYPES, editable=False)
    caption = models.CharField(max_length=255, blank=True)
    album = models.ForeignKey(Album, null=True, blank=True, on_delete=models.SET_NULL, related_name='items')
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name='items')
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        ext = os.path.splitext(self.file.name)[1].lower()
        self.media_type = self.VIDEO if ext in VIDEO_EXT else self.IMAGE
        super().save(*args, **kwargs)

    def __str__(self):
        return self.caption or os.path.basename(self.file.name)


# CHANGED: this used to be a delete() override, which Django skips for
# queryset deletes (like "Delete Selected"), leaving files behind on disk.
# A signal runs for both single and bulk deletes.
@receiver(post_delete, sender=MediaItem)
def remove_media_file(sender, instance, **kwargs):
    if instance.file:
        instance.file.storage.delete(instance.file.name)