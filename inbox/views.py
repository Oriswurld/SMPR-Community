from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import NewConversationForm, ReplyForm
from .models import Conversation, Message

MEMBER_BASE = 'core/dashboard_base.html'
ADMIN_BASE = 'dashboard/base.html'


def _with_preview(qs):
    last = Message.objects.filter(conversation=OuterRef('pk')).order_by('-created_at')
    return qs.annotate(last_body=Subquery(last.values('body')[:1]))


def admin_required(view):
    """Non-admins get a 404, so the admin inbox doesn't even look like it exists."""
    @login_required
    def wrapper(request, *args, **kwargs):
        if not services.is_admin(request.user):
            raise Http404
        return view(request, *args, **kwargs)
    wrapper.__name__ = view.__name__
    return wrapper


# =========================================================
# MEMBER SIDE
# =========================================================

@login_required
def member_list(request):
    qs = _with_preview(
        Conversation.objects.filter(member=request.user).annotate(
            unread=Count('messages', filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=F('member')),
                         distinct=True))
    )
    return render(request, 'inbox/list.html', {'conversations': qs})


@login_required
def member_new(request):
    form = NewConversationForm(request.POST or None)
    too_many = services.open_count(request.user) >= services.MAX_OPEN_PER_MEMBER

    if request.method == 'POST' and form.is_valid():
        if too_many:
            messages.error(request, 'You already have several open conversations. Please wait for a reply before starting another.')
        else:
            c = services.start_conversation(request.user, form.cleaned_data['subject'],
                                            form.cleaned_data['category'], form.cleaned_data['body'])
            messages.success(request, 'Message sent. The SMPR team will reply here, and you will get a notification.')
            return redirect('inbox:thread', pk=c.pk)
    return render(request, 'inbox/new.html', {'form': form, 'too_many': too_many})


@login_required
def member_thread(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, member=request.user)   # your own threads only
    form = ReplyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        services.add_message(conversation, request.user, form.cleaned_data['body'])
        return redirect('inbox:thread', pk=pk)

    services.mark_read(conversation, request.user)
    return render(request, 'inbox/thread.html', {
        'base_template': MEMBER_BASE, 'is_admin_view': False,
        'conversation': conversation, 'thread': conversation.messages.select_related('sender'), 'form': form,
    })


# =========================================================
# ADMIN SIDE
# =========================================================

@admin_required
def admin_list(request):
    show = request.GET.get('show', '')
    q = request.GET.get('q', '').strip()

    qs = _with_preview(
        Conversation.objects.select_related('member', 'assigned_to').annotate(
            unread=Count('messages', filter=Q(messages__read_at__isnull=True, messages__sender=F('member')),
                         distinct=True))
    )
    if show == 'open':
        qs = qs.filter(status=Conversation.Status.OPEN)
    elif show == 'closed':
        qs = qs.filter(status=Conversation.Status.CLOSED)
    elif show == 'unread':
        qs = qs.filter(unread__gt=0)
    elif show == 'mine':
        qs = qs.filter(assigned_to=request.user)
    if q:
        qs = qs.filter(Q(subject__icontains=q) | Q(member__username__icontains=q) |
                       Q(member__first_name__icontains=q) | Q(member__last_name__icontains=q) |
                       Q(messages__body__icontains=q)).distinct()

    page_obj = Paginator(qs, 15).get_page(request.GET.get('page'))
    return render(request, 'inbox/admin_list.html', {
        'conversations': page_obj, 'page_obj': page_obj, 'show': show, 'q': q,
    })


@admin_required
def admin_thread(request, pk):
    conversation = get_object_or_404(Conversation.objects.select_related('member', 'assigned_to'), pk=pk)
    form = ReplyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        services.add_message(conversation, request.user, form.cleaned_data['body'])
        if conversation.assigned_to_id is None:
            conversation.assigned_to = request.user          # first reply claims it
            conversation.save(update_fields=['assigned_to'])
        return redirect('inbox_admin:thread', pk=pk)

    services.mark_read(conversation, request.user)
    return render(request, 'inbox/thread.html', {
        'base_template': ADMIN_BASE, 'is_admin_view': True,
        'conversation': conversation, 'thread': conversation.messages.select_related('sender'), 'form': form,
    })


@admin_required
@require_POST
def admin_status(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk)
    conversation.status = Conversation.Status.CLOSED if conversation.is_open else Conversation.Status.OPEN
    conversation.save(update_fields=['status'])
    messages.success(request, f'Conversation {"reopened" if conversation.is_open else "closed"}.')
    return redirect('inbox_admin:thread', pk=pk)


@admin_required
@require_POST
def admin_claim(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk)
    conversation.assigned_to = None if conversation.assigned_to_id == request.user.pk else request.user
    conversation.save(update_fields=['assigned_to'])
    return redirect('inbox_admin:thread', pk=pk)
