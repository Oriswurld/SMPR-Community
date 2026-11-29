from django.shortcuts import render
from .models import Album, Category, MediaItem


def gallery(request):
    items = list(
        MediaItem.objects.select_related('album', 'category')
        .order_by('-created_at')
    )
    categories = Category.objects.all()
    albums = Album.objects.select_related('cover').all()

    photo_items = [i for i in items if i.media_type == MediaItem.IMAGE]
    photo_count = len(photo_items)
    video_count = sum(1 for i in items if i.media_type == MediaItem.VIDEO)

    # Collect album covers + latest uploaded photos (deduplicated, up to 6)
    featured_photos = []
    seen_ids = set()
    for album in albums:
        cover = album.cover_item
        if cover and cover.pk not in seen_ids:
            featured_photos.append(cover)
            seen_ids.add(cover.pk)
    for p in photo_items:
        if len(featured_photos) >= 6:
            break
        if p.pk not in seen_ids:
            featured_photos.append(p)
            seen_ids.add(p.pk)

    context = {
        'items': items,
        'categories': categories,
        'albums': albums,
        'featured_photos': featured_photos,
        'photo_count': photo_count,
        'video_count': video_count,
        'category_count': categories.count() or albums.count(),
    }

    if request.user.is_authenticated:
        return render(request, 'gallery/dashboard_gallery.html', context)

    return render(request, 'gallery/gallery.html', context)