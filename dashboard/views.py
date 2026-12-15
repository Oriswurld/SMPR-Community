import csv
from decimal import Decimal
from django.contrib import messages
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
# from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.db.models import Count, OuterRef, Q, Subquery,Sum
from django.urls import reverse
from django.views.decorators.http import require_POST
from notifications.services import notify_all
from notifications.services import notify
from django.views.generic import (CreateView, DeleteView, DetailView,
                                  ListView, TemplateView, UpdateView)

from core.models import (CommunityAnnouncement, CommunityComment,
                         CommunityPost, Poll, UserProfile)
from events.models import Event, EventRegistration  
from gallery.models import Album, Category, MediaItem
 
from datetime import timedelta
from gallery.views import build_gallery_context

from . import forms as f
from .models import AdminActionLog, log_action
from .permissions import AdminRequiredMixin, SuperuserRequiredMixin
from core.models import Nomination, PollOption 
S = EventRegistration.Status

User = get_user_model()
PER_PAGE = 20


# ------------------------------------------------------------------ helpers
class ListBase(AdminRequiredMixin, ListView):
    paginate_by = PER_PAGE


class FormBase(AdminRequiredMixin):
    """Shared create/update behaviour: template, flash message, audit log."""
    template_name = 'dashboard/form.html'
    title = ''
    log_label = ''

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx['title'] = self.title
        return ctx

    def form_valid(self, form):
        resp = super().form_valid(form)
        messages.success(self.request, f'{self.log_label} saved.')
        log_action(self.request.user, f'Saved {self.log_label}', self.object)
        return resp


class DeleteBase(AdminRequiredMixin, DeleteView):
    template_name = 'dashboard/confirm_delete.html'
    log_label = ''

    def form_valid(self, form):
        log_action(self.request.user, f'Deleted {self.log_label}', self.object)
        messages.success(self.request, f'{self.log_label} deleted.')
        return super().form_valid(form)


class ToggleBase(AdminRequiredMixin, View):
    model, field, success_url_name, label = None, None, None, ''

    def post(self, request, pk):
        obj = get_object_or_404(self.model, pk=pk)
        setattr(obj, self.field, not getattr(obj, self.field))
        obj.save()
        state = 'on' if getattr(obj, self.field) else 'off'
        log_action(request.user, f'{self.label} turned {state}', obj)
        messages.success(request, f'{self.label} turned {state}.')
        return redirect(request.POST.get('next') or self.success_url_name)


def get_profile(user):
    return UserProfile.objects.get_or_create(user=user)[0]


# ------------------------------------------------------------------ home
class DashboardHome(AdminRequiredMixin, TemplateView):
    template_name = 'dashboard/home.html'

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        now = timezone.now()
        ctx.update(
            total_members=User.objects.count(),
            suspended=User.objects.filter(is_active=False).count(),
            admins=User.objects.filter(is_staff=True).count(),
            upcoming_events=Event.objects.filter(start_at__gte=now).count(),
            drafts=Event.objects.filter(is_published=False).count(),
            posts=CommunityPost.objects.count(),
            comments=CommunityComment.objects.count(),
            media=MediaItem.objects.count(),
            active_polls=Poll.objects.filter(is_active=True).count(),
            pending_nominations=Nomination.objects.filter(status='pending').count(),
            recent_members=User.objects.order_by('-date_joined')[:5],
            recent_actions=AdminActionLog.objects.select_related('admin')[:10],
        )
        return ctx


# ------------------------------------------------------------------ members
class MemberList(ListBase):
    template_name = 'dashboard/members/list.html'
    context_object_name = 'members'

    def get_queryset(self):
        qs = (User.objects.select_related('profile')
              .annotate(post_count=Count('community_posts', distinct=True)))
        q = self.request.GET.get('q', '').strip()
        flt = self.request.GET.get('filter', '')
        if q:
            qs = qs.filter(
                Q(username__icontains=q) | Q(email__icontains=q) |
                Q(first_name__icontains=q) | Q(last_name__icontains=q) |
                Q(profile__instagram_handles__icontains=q))
        if flt == 'suspended':
            qs = qs.filter(is_active=False)
        elif flt == 'admins':
            qs = qs.filter(is_staff=True)
        elif flt in ('pending', 'active', 'expired'):
            qs = qs.filter(profile__membership_status=flt)
        return qs.order_by('-date_joined')


class MemberDetail(AdminRequiredMixin, DetailView):
    model = User
    template_name = 'dashboard/members/detail.html'
    context_object_name = 'member'

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        m = self.object
        ctx['profile'] = get_profile(m)
        ctx['recent_posts'] = m.community_posts.all()[:5]
        ctx['recent_comments'] = m.community_comments.select_related('post')[:5]
        ctx['post_count'] = m.community_posts.count()
        ctx['comment_count'] = m.community_comments.count()
        return ctx


class MemberEdit(AdminRequiredMixin, View):
    template_name = 'dashboard/form.html'

    def _form(self, request, member, data=None):
        profile = get_profile(member)
        return f.MembershipForm(data, instance=profile,
                                initial={'first_name': member.first_name, 'last_name': member.last_name})

    def get(self, request, pk):
        member = get_object_or_404(User, pk=pk)
        return render(request, self.template_name, {'form': self._form(request, member),
                                                    'title': f'Edit membership: {member.username}'})

    def post(self, request, pk):
        member = get_object_or_404(User, pk=pk)
        form = self._form(request, member, request.POST)
        if form.is_valid():
            form.save()
            member.first_name = form.cleaned_data['first_name']
            member.last_name = form.cleaned_data['last_name']
            member.save(update_fields=['first_name', 'last_name'])
            log_action(request.user, 'Updated membership', member)
            messages.success(request, 'Membership updated.')
            return redirect('dashboard:member_detail', pk=pk)
        return render(request, self.template_name, {'form': form, 'title': f'Edit membership: {member.username}'})


class MemberSuspendToggle(AdminRequiredMixin, View):
    def post(self, request, pk):
        member = get_object_or_404(User, pk=pk)
        if member == request.user or member.is_superuser:
            messages.error(request, 'You cannot suspend yourself or a superuser.')
            return redirect('dashboard:member_detail', pk=pk)
        if member.is_staff and not request.user.is_superuser:
            raise PermissionDenied
        profile = get_profile(member)
        if member.is_active:
            member.is_active = False
            profile.suspended_at = timezone.now()
            profile.suspension_reason = request.POST.get('reason', '').strip()
            action = 'Suspended'
        else:
            member.is_active = True
            profile.suspended_at = None
            profile.suspension_reason = ''
            action = 'Reactivated'
        member.save(update_fields=['is_active'])
        profile.save()
        log_action(request.user, f'{action} account', member)
        messages.success(request, f'{member.username} {action.lower()}.')
        return redirect('dashboard:member_detail', pk=pk)


class MemberAdminToggle(SuperuserRequiredMixin, View):
    """Only superusers can make/remove admins."""
    def post(self, request, pk):
        member = get_object_or_404(User, pk=pk)
        if member == request.user:
            messages.error(request, 'You cannot change your own admin status.')
        elif member.is_superuser:
            messages.error(request, 'Superuser status is managed outside the dashboard.')
        else:
            member.is_staff = not member.is_staff
            member.save(update_fields=['is_staff'])
            word = 'promoted to admin' if member.is_staff else 'removed as admin'
            log_action(request.user, f'{member.username} {word}', member)
            messages.success(request, f'{member.username} {word}.')
        return redirect('dashboard:member_detail', pk=pk)


# ------------------------------------------------------------------ events
class EventList(ListBase):
    template_name = 'dashboard/events/list.html'
    context_object_name = 'events'

    def get_queryset(self):
        qs = Event.objects.all()
        flt = self.request.GET.get('filter', '')
        now = timezone.now()
        if flt == 'upcoming':
            qs = qs.filter(start_at__gte=now)
        elif flt == 'past':
            qs = qs.filter(start_at__lt=now)
        elif flt == 'draft':
            qs = qs.filter(is_published=False)
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(location__icontains=q))
        return qs.order_by('-start_at')


class EventCreate(FormBase, CreateView):
    model, form_class, title, log_label = Event, f.EventForm, 'Create event', 'Event'
    success_url = reverse_lazy('dashboard:event_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class EventUpdate(FormBase, UpdateView):
    model, form_class, title, log_label = Event, f.EventForm, 'Edit event', 'Event'
    success_url = reverse_lazy('dashboard:event_list')


class EventDelete(DeleteBase):
    model, log_label = Event, 'Event'
    success_url = reverse_lazy('dashboard:event_list')


class EventPublishToggle(ToggleBase):
    model, field, label = Event, 'is_published', 'Published'
    success_url_name = 'dashboard:event_list'
class EventAttendees(AdminRequiredMixin, View):
    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        live = event.registrations.exclude(status=S.CANCELLED)
        stats = {
            'registered': live.count(),
            'paid': live.filter(status=S.PAID).count(),
            'unpaid': live.filter(status=S.PENDING).count(),
            'expected': live.exclude(status__in=[S.WAIVED, S.FREE]).aggregate(t=Sum('amount_due'))['t'] or Decimal('0'),
            'collected': live.filter(status=S.PAID).aggregate(t=Sum('amount_paid'))['t'] or Decimal('0'),
        }
        return render(request, 'dashboard/event_attendees.html', {
            'event': event, 'registrations': _registrations(event, request), 'stats': stats,
            'active_status': request.GET.get('status', ''), 'q': request.GET.get('q', ''),
            'methods': EventRegistration.Method.choices,
        })


class RegistrationMark(AdminRequiredMixin, View):
    def post(self, request, pk):
        reg = get_object_or_404(EventRegistration.objects.select_related('event', 'user'), pk=pk)
        action = request.POST.get('action')
        now = timezone.now()

        if action == 'paid':
            reg.status = S.PAID
            reg.amount_paid = reg.amount_due
            method = request.POST.get('method', '')
            reg.payment_method = method if method in EventRegistration.Method.values else ''
            reg.payment_reference = request.POST.get('reference', '').strip()[:120]
            note = 'Your payment has been confirmed. See you there!'
            title = f'Payment confirmed for {reg.event.title}'
        elif action == 'waived':
            reg.status, reg.amount_paid, reg.payment_method, reg.payment_reference = S.WAIVED, 0, '', ''
            title, note = f'Your spot at {reg.event.title} is confirmed', 'No payment is needed.'
        elif action == 'pending':
            reg.status = S.FREE if reg.event.is_free else S.PENDING
            reg.amount_paid, reg.payment_method, reg.payment_reference = 0, '', ''
            title = note = ''
        elif action == 'cancelled':
            reg.status, reg.cancelled_at = S.CANCELLED, now
            title, note = f'Your registration for {reg.event.title} was cancelled', 'Message the SMPR admins if this is a mistake.'
        else:
            messages.error(request, 'Unknown action.')
            return redirect('dashboard:event_attendees', pk=reg.event_id)

        reg.marked_by, reg.marked_at = request.user, now
        reg.save()
        log_action(request.user, f'Registration marked {action}', f'{reg.user.username} → {reg.event.title}')
        if title:
            notify(reg.user, 'event', title, body=note, url=reverse('events'), actor=request.user)

        messages.success(request, f'{reg.user.username}: {reg.get_status_display().lower()}.')
        back = request.POST.get('next', '')
        return redirect(back if back.startswith('/smpr-admin/') else reverse('dashboard:event_attendees', args=[reg.event_id]))


class EventAttendeesCSV(AdminRequiredMixin, View):
    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = f'attachment; filename="attendees-{event.pk}.csv"'
        w = csv.writer(resp)
        w.writerow(['Username', 'Name', 'Email', 'Status', 'Amount due', 'Amount paid', 'Method', 'Reference', 'Registered'])
        for r in event.registrations.select_related('user'):
            u = r.user
            w.writerow([_safe(u.username), _safe(u.get_full_name()), _safe(u.email), r.get_status_display(),
                        r.amount_due, r.amount_paid, r.get_payment_method_display(), _safe(r.payment_reference),
                        r.created_at.strftime('%Y-%m-%d %H:%M')])
        return resp

def _registrations(event, request):
    qs = event.registrations.select_related('user')
    status = request.GET.get('status', '')
    if status == 'unpaid':
        qs = qs.filter(status=S.PENDING)
    elif status in {S.PAID, S.WAIVED, S.FREE, S.CANCELLED}:
        qs = qs.filter(status=status)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(user__username__icontains=q) | Q(user__first_name__icontains=q) |
                       Q(user__last_name__icontains=q) | Q(user__email__icontains=q))
    return qs


def _safe(v):
    """Stop spreadsheet formulas in exported text (=, +, -, @ at the start of a cell)."""
    v = '' if v is None else str(v)
    return "'" + v if v[:1] in '=+-@' else v




# ------------------------------------------------------------------ announcements
# class AnnouncementList(ListBase):
#     template_name = 'dashboard/announcements/list.html'
#     context_object_name = 'announcements'
#     queryset = CommunityAnnouncement.objects.all()
class CommunityAdmin(AdminRequiredMixin, View):
    def get(self, request):
        announcements = CommunityAnnouncement.objects.order_by('-is_pinned', '-created_at')
        page_obj = Paginator(announcements, 5).get_page(request.GET.get('page'))
        posts = (CommunityPost.objects.select_related('author')
                 .annotate(like_total=Count('likes', distinct=True),
                           comment_total=Count('comments', distinct=True))
                 .order_by('-created_at')[:8])
        week_ago = timezone.now() - timedelta(days=7)
        stats = {
            'live': CommunityAnnouncement.objects.filter(is_published=True).count(),
            'hidden': CommunityAnnouncement.objects.filter(is_published=False).count(),
            'posts': CommunityPost.objects.count(),
            'new_posts': CommunityPost.objects.filter(created_at__gte=week_ago).count(),
        }
        return render(request, 'dashboard/community.html', {'page_obj': page_obj, 'posts': posts, 'stats': stats})



# same decorator(s) as community_admin

class CommunityPostCreate(AdminRequiredMixin, View):
    def post(self, request):
        content = request.POST.get('content', '').strip()[:2000]
        if not content:
            messages.error(request, 'Write something before sharing.')
        else:
            CommunityPost.objects.create(author=request.user, content=content)
            messages.success(request, 'Post shared with the community.')
        return redirect('dashboard:community')


class AnnouncementCreate(FormBase, CreateView):
    model, form_class, title, log_label = CommunityAnnouncement, f.AnnouncementForm, 'New announcement', 'Announcement'
    success_url = reverse_lazy('dashboard:announcement_list')


class AnnouncementUpdate(FormBase, UpdateView):
    model, form_class, title, log_label = CommunityAnnouncement, f.AnnouncementForm, 'Edit announcement', 'Announcement'
    success_url = reverse_lazy('dashboard:announcement_list')


class AnnouncementDelete(DeleteBase):
    model, log_label = CommunityAnnouncement, 'Announcement'
    success_url = reverse_lazy('dashboard:announcement_list')


class AnnouncementPinToggle(ToggleBase):
    model, field, label = CommunityAnnouncement, 'is_pinned', 'Pinned'
    success_url_name = 'dashboard:announcement_list'


class AnnouncementPublishToggle(ToggleBase):
    model, field, label = CommunityAnnouncement, 'is_published', 'Published'
    success_url_name = 'dashboard:announcement_list'


# ------------------------------------------------------------------ gallery

class MediaList(ListBase):
    template_name = 'dashboard/gallery/list.html'
    context_object_name = 'items'
    paginate_by = 24

    SORTS = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'caption': 'caption',
    }

    def get_queryset(self):
        qs = MediaItem.objects.select_related('album', 'category')
        g = self.request.GET
        if g.get('album') == 'none':                 # NEW: items that are in no album
            qs = qs.filter(album__isnull=True)
        elif g.get('album', '').isdigit():
            qs = qs.filter(album_id=g['album'])
        if g.get('category', '').isdigit():
            qs = qs.filter(category_id=g['category'])
        if g.get('type') in ('image', 'video'):
            qs = qs.filter(media_type=g['type'])
        if g.get('q'):
            qs = qs.filter(caption__icontains=g['q'])
        return qs.order_by(self.SORTS.get(g.get('sort'), '-created_at'), '-pk')   # NEW: sorting

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx['albums'] = Album.objects.all()
        ctx['categories'] = Category.objects.all()
        # NEW: numbers for the summary strip (whole gallery, not just this page)
        ctx['stats'] = MediaItem.objects.aggregate(
            photos=Count('pk', filter=Q(media_type=MediaItem.IMAGE)),
            videos=Count('pk', filter=Q(media_type=MediaItem.VIDEO)),
            unsorted=Count('pk', filter=Q(album__isnull=True)),
        )
        ctx['stats']['albums'] = ctx['albums'].count()
        ctx['sort'] = self.request.GET.get('sort', 'newest')
        return ctx


class MediaUpload(AdminRequiredMixin, View):
    template_name = 'dashboard/gallery/media_upload.html'

    def get(self, request):
        return render(request, self.template_name, {'form': f.MediaUploadForm(), 'title': 'Upload photos / videos'})

    def post(self, request):
        form = f.MediaUploadForm(request.POST, request.FILES)
        if form.is_valid():
            d = form.cleaned_data
            with transaction.atomic():
                for file in d['files']:
                    MediaItem.objects.create(file=file, caption=d['caption'], album=d['album'],
                                             category=d['category'], uploaded_by=request.user)
            log_action(request.user, f'Uploaded {len(d["files"])} media file(s)')
            n = len(d['files'])
            where = f" in {d['album'].title}" if d['album'] else ''
            notify_all('gallery', f"{n} new moment{'s' if n != 1 else ''}{where}",
                body=d['caption'], url=reverse('gallery'), actor=request.user)
            messages.success(request, f'{len(d["files"])} file(s) uploaded.')
            return redirect('dashboard:media_list')
        return render(request, self.template_name, {'form': form, 'title': 'Upload photos / videos'})

class MediaUpdate(FormBase, UpdateView):
    model, form_class, title, log_label = MediaItem, f.MediaEditForm, 'Edit caption / album / category', 'Media'
    success_url = reverse_lazy('dashboard:media_list')


class MediaDelete(DeleteBase):
    model, log_label = MediaItem, 'Media'
    success_url = reverse_lazy('dashboard:media_list')


class MediaBulkAction(AdminRequiredMixin, View):
    """Select several items in the grid, then delete or move them."""
    def post(self, request):
        ids = request.POST.getlist('ids')
        qs = MediaItem.objects.filter(pk__in=ids)
        action = request.POST.get('action')
        if action == 'delete':
            n = qs.count()
            for item in qs:
                item.delete()
            log_action(request.user, f'Bulk deleted {n} media item(s)')
            messages.success(request, f'{n} item(s) deleted.')
        elif action == 'assign':
            update = {}
            if request.POST.get('album'):
                update['album_id'] = request.POST['album']
            if request.POST.get('category'):
                update['category_id'] = request.POST['category']
            if update:
                qs.update(**update)
                messages.success(request, 'Items updated.')
        return redirect('dashboard:media_list')



class AlbumList(ListBase):
    template_name = 'dashboard/gallery/albums.html'
    context_object_name = 'albums'

    def get_queryset(self):
        # NEW: each album also gets its cover. A hand-picked cover wins,
        # otherwise the newest photo. One query for the whole page, not one per album.
        newest_photo = (MediaItem.objects
                        .filter(album=OuterRef('pk'), media_type=MediaItem.IMAGE)
                        .order_by('-created_at'))
        return (Album.objects
                .select_related('cover')
                .annotate(item_count=Count('items'),
                          auto_cover=Subquery(newest_photo.values('file')[:1])))


class AlbumCreate(FormBase, CreateView):
    model, form_class, title, log_label = Album, f.AlbumForm, 'Create album', 'Album'
    template_name = 'dashboard/gallery/album_form.html'       # NEW
    success_url = reverse_lazy('dashboard:album_list')


class AlbumUpdate(FormBase, UpdateView):
    model, form_class, title, log_label = Album, f.AlbumForm, 'Edit album', 'Album'
    template_name = 'dashboard/gallery/album_form.html'       # NEW
    success_url = reverse_lazy('dashboard:album_list')


class AlbumDelete(DeleteBase):   # photos are kept (album set to NULL)
    model, log_label = Album, 'Album'
    success_url = reverse_lazy('dashboard:album_list')


class CategoryList(ListBase):
    template_name = 'dashboard/gallery/categories.html'
    context_object_name = 'categories'
    queryset = Category.objects.annotate(item_count=Count('items'))


class CategoryCreate(FormBase, CreateView):
    model, form_class, title, log_label = Category, f.CategoryForm, 'Create category', 'Category'
    success_url = reverse_lazy('dashboard:category_list')


class CategoryUpdate(FormBase, UpdateView):
    model, form_class, title, log_label = Category, f.CategoryForm, 'Edit category', 'Category'
    success_url = reverse_lazy('dashboard:category_list')


class CategoryDelete(DeleteBase):
    model, log_label = Category, 'Category'
    success_url = reverse_lazy('dashboard:category_list')


# ------------------------------------------------------------------ polls
class PollList(ListBase):
    template_name = 'dashboard/polls/list.html'
    context_object_name = 'polls'

    def get_queryset(self):
        return Poll.objects.annotate(
            voters=Count('votes__user', distinct=True), option_count=Count('options', distinct=True))


class PollFormMixin(AdminRequiredMixin):
    model = Poll
    form_class = f.PollForm
    template_name = 'dashboard/polls/form.html'
    title = ''
    success_url = reverse_lazy('dashboard:poll_list')

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx['title'] = self.title
        if self.request.POST:
            ctx['formset'] = f.PollOptionFormSet(self.request.POST, instance=self.object)
        else:
            ctx['formset'] = f.PollOptionFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        formset = f.PollOptionFormSet(self.request.POST, instance=form.instance)
        if not formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))

        filled_options = [
            subform for subform in formset.forms
            if subform.cleaned_data
            and not subform.cleaned_data.get('DELETE', False)
            and subform.cleaned_data.get('text', '').strip()
        ]

        if not form.cleaned_data.get('accepts_nominations') and len(filled_options) < 2:
            form.add_error(
                'accepts_nominations',
                'Add at least 2 options, or check "Accepts nominations" so members can submit nominees first.',
            )
            return self.render_to_response(self.get_context_data(form=form))

        with transaction.atomic():
            if not form.instance.pk:
                form.instance.created_by = self.request.user
            self.object = form.save()
            formset.instance = self.object
            formset.save()
        log_action(self.request.user, 'Saved poll', self.object)
        messages.success(self.request, 'Poll saved.')
        return redirect(self.success_url)

class PollCreate(PollFormMixin, CreateView):
    title = 'Create poll'


class PollUpdate(PollFormMixin, UpdateView):
    title = 'Edit poll'


class PollDelete(DeleteBase):
    model, log_label = Poll, 'Poll'
    success_url = reverse_lazy('dashboard:poll_list')


class PollActiveToggle(ToggleBase):
    model, field, label = Poll, 'is_active', 'Voting open'
    success_url_name = 'dashboard:poll_list'


class PollResults(AdminRequiredMixin, DetailView):
    model = Poll
    template_name = 'dashboard/polls/results.html'

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        poll = self.object
        options = list(poll.options.prefetch_related('votes__user'))
        total = sum(o.votes.count() for o in options)
        for o in options:
            o.voter_list = [v.user for v in o.votes.all()]
            o.n = len(o.voter_list)
            o.percent = round(o.n * 100 / total, 1) if total else 0
        ctx.update(
            options=options,
            total_votes=total,
            voters=poll.votes.values('user').distinct().count(),
        )
        return ctx

class PollPublishToggle(AdminRequiredMixin, View):
    def post(self, request, pk):
        poll = get_object_or_404(Poll, pk=pk)
        if poll.results_published:
            poll.results_published = False
            poll.save()
            messages.success(request, 'Results hidden from members.')
        elif not poll.has_ended:
            messages.error(request, 'Close voting first, then publish the results.')
        else:
            poll.results_published = True
            poll._announce_results = True
            poll.save()
            messages.success(request, 'Results are now visible to members.')
        return redirect('dashboard:poll_list')
# ------------------------------------------------------------------ posts & comments
class PostList(ListBase):
    template_name = 'dashboard/posts/list.html'
    context_object_name = 'posts'

    def get_queryset(self):
        qs = (CommunityPost.objects.select_related('author')
              .annotate(like_count=Count('likes', distinct=True), comment_count=Count('comments', distinct=True)))
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(content__icontains=q) | Q(author__username__icontains=q))
        return qs


class PostDetail(AdminRequiredMixin, DetailView):
    model = CommunityPost
    template_name = 'dashboard/posts/detail.html'
    context_object_name = 'post'

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx['comments'] = self.object.comments.select_related('author')
        return ctx


class PostDelete(DeleteBase):
    model, log_label = CommunityPost, 'Post'
    success_url = reverse_lazy('dashboard:post_list')


class CommentList(ListBase):
    template_name = 'dashboard/posts/comments.html'
    context_object_name = 'comments'

    def get_queryset(self):
        qs = CommunityComment.objects.select_related('author', 'post').order_by('-created_at')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(content__icontains=q) | Q(author__username__icontains=q))
        return qs


class CommentDelete(DeleteBase):
    model, log_label = CommunityComment, 'Comment'
    success_url = reverse_lazy('dashboard:comment_list')


# ------------------------------------------------------------------ audit log
class ActionLogList(ListBase):
    template_name = 'dashboard/logs.html'
    context_object_name = 'logs'

    def get_queryset(self):
        qs = AdminActionLog.objects.select_related('admin')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(action__icontains=q) | Q(target__icontains=q) | Q(admin__username__icontains=q)
            )
        return qs



class NominationList(ListBase):
    template_name = 'dashboard/nominations/list.html'
    context_object_name = 'nominations'

    def get_queryset(self):
        status = self.request.GET.get('status', 'pending')
        qs = Nomination.objects.select_related('poll', 'nominated_by', 'reviewed_by').order_by('-created_at')
        if status in ('pending', 'approved', 'rejected'):
            qs = qs.filter(status=status)
        poll_id = self.request.GET.get('poll', '')
        if poll_id.isdigit():
            qs = qs.filter(poll_id=poll_id)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx['status'] = self.request.GET.get('status', 'pending')
        ctx['polls'] = Poll.objects.order_by('-created_at')
        ctx['pending_count'] = Nomination.objects.filter(status=Nomination.Status.PENDING).count()
        return ctx


class NominationApprove(AdminRequiredMixin, View):
    def post(self, request, pk):
        with transaction.atomic():
            nom = get_object_or_404(Nomination.objects.select_for_update(), pk=pk)
            name = ' '.join(request.POST.get('nominee', nom.nominee).split())[:200] or nom.nominee

            if nom.status != Nomination.Status.PENDING:
                messages.error(request, 'This nomination has already been reviewed.')
            else:
                option = nom.poll.options.filter(text__iexact=name).first()
                if not option:
                    option = PollOption.objects.create(poll=nom.poll, text=name)

                # Approve this nomination and any duplicate pending nominations for the same person
                Nomination.objects.filter(
                    poll=nom.poll,
                    nominee_key=nom.nominee_key,
                    status=Nomination.Status.PENDING,
                ).update(
                    option=option,
                    nominee=name,
                    status=Nomination.Status.APPROVED,
                    reviewed_by=request.user,
                    reviewed_at=timezone.now(),
                )
                log_action(request.user, 'Approved nomination', f'{name} → {nom.poll}')
                messages.success(request, f'"{name}" added to the ballot.')
        return redirect('dashboard:nomination_list')


class NominationReject(AdminRequiredMixin, View):
    def post(self, request, pk):
        nom = get_object_or_404(Nomination, pk=pk, status=Nomination.Status.PENDING)
        Nomination.objects.filter(
            poll=nom.poll,
            nominee_key=nom.nominee_key,
            status=Nomination.Status.PENDING,
        ).update(
            status=Nomination.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        log_action(request.user, 'Rejected nomination', nom.nominee)
        messages.success(request, f'Rejected nomination for "{nom.nominee}".')
        return redirect('dashboard:nomination_list')

class PollNominationsToggle(ToggleBase):
    model, field, label = Poll, 'accepts_nominations', 'Nominations'
    success_url_name = 'dashboard:poll_list'

class GalleryPreview(AdminRequiredMixin, View):
    """Admin-side preview of the member gallery page."""
    def get(self, request):
        return render(request, 'dashboard/gallery_preview.html', build_gallery_context())