from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .models import Notification


@login_required
@require_GET
def feed(request):
    """Latest notifications as JSON, used by the bell dropdown."""
    mine = Notification.objects.filter(recipient=request.user)
    return JsonResponse({
        'unread': mine.filter(is_read=False).count(),
        'items': [n.as_dict() for n in mine[:4]],   # the 4 most recent
        'total': mine.count(),
        'all_url': reverse('notifications:list'),
    })


@login_required
@require_GET
def open_one(request, pk):
    """Mark one as read, then go to the page it points at."""
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not n.is_read:
        n.is_read = True
        n.save(update_fields=['is_read'])
    target = n.url
    if not target or not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = reverse('notifications:list')
    return redirect(target)


@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    if request.headers.get('x-requested-with') == 'fetch':
        return JsonResponse({'unread': 0})
    return redirect(request.POST.get('next') or 'notifications:list')


@login_required
def notification_list(request):
    only_unread = request.GET.get('show') == 'unread'
    qs = Notification.objects.filter(recipient=request.user)
    if only_unread:
        qs = qs.filter(is_read=False)
    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return render(request, 'notifications/list.html', {'page_obj': page, 'only_unread': only_unread})