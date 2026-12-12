from collections import defaultdict
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Max, Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.utils import timezone
from gallery.models import MediaItem
from dashboard.permissions import is_dashboard_admin
from .forms import ProfileUpdateForm, StyledPasswordChangeForm
import re
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_GET

_USERNAME_RE = re.compile(r'^[\w.-]{3,30}$')

from .models import (
    CommunityAnnouncement,
    CommunityComment,
    CommunityPost,
    CommunityPostLike,
    Nomination,
    Poll,
    PollOption,
    PollVote,
    UserProfile,
    nominee_key,
)

User = get_user_model()
MAX_NOMINATIONS_PER_USER = 3   # different names per poll; rejected ones don't count
AUTO_APPROVE_NOMINATIONS = 3


def home(request):
    return render(request, 'core/home.html')


def about(request):
    selected_base = (
        'core/dashboard_base.html'
        if request.user.is_authenticated
        else 'base.html'
    )

    return render(request, 'core/about.html', {
        'base_template': selected_base
    })


def community(request):
    if request.user.is_authenticated:
        announcements = CommunityAnnouncement.objects.filter(
            is_published=True
        ).order_by('-is_pinned', '-created_at')

        posts = CommunityPost.objects.select_related(
            'author'
        ).all()[:3]

        return render(
            request,
            'core/dashboard_community.html',
            {
                'announcements': announcements,
                'posts': posts,
            }
        )

    return render(request, 'core/community.html')


@login_required
def create_community_post(request):
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        next_page = request.POST.get('next', 'community')

        if content:
            CommunityPost.objects.create(
                author=request.user,
                content=content
            )
            messages.success(request, 'Your post has been shared!')
        else:
            messages.error(request, 'Please write something before posting.')

        if next_page == 'discussions':
            return redirect('discussions')

        return redirect('community')

    return redirect('community')


@login_required
def discussions(request):
    posts = CommunityPost.objects.select_related(
        'author'
    ).prefetch_related(
        Prefetch(
            'comments',
            queryset=CommunityComment.objects.select_related(
                'author'
            ).order_by('-created_at')[:2],
            to_attr='visible_comments'
        )
    ).all()

    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    liked_post_ids = list(
        CommunityPostLike.objects.filter(
            user=request.user,
            post__in=page_obj.object_list
        ).values_list('post_id', flat=True)
    )

    return render(
        request,
        'core/dashboard_discussions.html',
        {
            'page_obj': page_obj,
            'liked_post_ids': liked_post_ids,
        }
    )


@login_required
def load_more_comments(request, post_id):
    post = get_object_or_404(CommunityPost, id=post_id)

    offset = max(int(request.GET.get('offset', 2)), 0)
    limit = min(max(int(request.GET.get('limit', 10)), 1), 20)

    total_comments = post.comments.count()

    comments = post.comments.select_related(
        'author'
    ).order_by('-created_at')[offset:offset + limit]

    comments_data = []

    for comment in comments:
        comments_data.append({
            'id': comment.id,
            'author': comment.author.username,
            'content': comment.content,
            'created_at': comment.created_at.isoformat(),
            'updated_at': comment.updated_at.isoformat(),
            'is_owner': comment.author_id == request.user.id,
            'edit_url': reverse(
                'edit_community_comment',
                args=[comment.id]
            ),
            'delete_url': reverse(
                'delete_community_comment',
                args=[comment.id]
            ),
        })

    return JsonResponse({
        'success': True,
        'comments': comments_data,
        'total_comments': total_comments,
        'loaded_comments': offset + len(comments),
        'has_more': offset + len(comments) < total_comments,
    })


@login_required
@require_POST
def toggle_post_like(request, post_id):
    post = get_object_or_404(CommunityPost, id=post_id)

    like, created = CommunityPostLike.objects.get_or_create(
        post=post,
        user=request.user
    )

    if not created:
        like.delete()

    liked = created
    like_count = post.likes.count()

    return JsonResponse({
        'liked': liked,
        'like_count': like_count,
    })


@login_required
@require_POST
def create_community_comment(request, post_id):
    post = get_object_or_404(CommunityPost, id=post_id)
    content = request.POST.get('content', '').strip()

    if not content:
        return JsonResponse({
            'success': False,
            'error': 'Comment cannot be empty.'
        }, status=400)

    if len(content) > 1000:
        return JsonResponse({
            'success': False,
            'error': 'Comment is too long.'
        }, status=400)

    comment = CommunityComment.objects.create(
        post=post,
        author=request.user,
        content=content
    )

    return JsonResponse({
        'success': True,
        'comment': {
            'id': comment.id,
            'author': comment.author.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime(
                '%b %d, %Y · %I:%M %p'
            ),
            'edit_url': reverse(
                'edit_community_comment',
                args=[comment.id]
            ),
            'delete_url': reverse(
                'delete_community_comment',
                args=[comment.id]
            )
        },
        'comment_count': post.comments.count()
    })


@login_required
@require_POST
def edit_community_comment(request, comment_id):
    comment = get_object_or_404(
        CommunityComment,
        id=comment_id
    )

    if comment.author != request.user:
        return JsonResponse({
            'success': False,
            'error': 'You can only edit your own comments.'
        }, status=403)

    content = request.POST.get('content', '').strip()

    if not content:
        return JsonResponse({
            'success': False,
            'error': 'Comment cannot be empty.'
        }, status=400)

    if len(content) > 1000:
        return JsonResponse({
            'success': False,
            'error': 'Comment is too long.'
        }, status=400)

    if content == comment.content:
        return JsonResponse({
            'success': True,
            'content': comment.content,
            'updated_at': comment.updated_at.strftime(
                '%b %d, %Y · %I:%M %p'
            ),
            'was_edited': comment.updated_at > comment.created_at
        })

    comment.content = content
    comment.is_edited = True

    comment.save(update_fields=[
        'content',
        'updated_at',
        'is_edited'
    ])

    return JsonResponse({
        'success': True,
        'content': comment.content,
        'updated_at': comment.updated_at.strftime(
            '%b %d, %Y · %I:%M %p'
        ),
        'was_edited': True
    })


@login_required
@require_POST
def delete_community_comment(request, comment_id):
    comment = get_object_or_404(
        CommunityComment,
        id=comment_id
    )

    if comment.author != request.user:
        return JsonResponse({
            'success': False,
            'error': 'You can only delete your own comments.'
        }, status=403)

    post = comment.post
    comment.delete()

    return JsonResponse({
        'success': True,
        'comment_count': post.comments.count()
    })


def _post_auth_redirect(request, user):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)

    if is_dashboard_admin(user):
        return redirect('dashboard:home')

    return redirect('dashboard')


def auth_page(request):
    if request.user.is_authenticated:
        if is_dashboard_admin(request.user):
            return redirect('dashboard:home')
        return redirect('dashboard')

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # LOGIN
        if form_type == 'login':
            username_or_email = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')

            user = User.objects.filter(
                username__iexact=username_or_email
            ).first()

            if user is None and '@' in username_or_email:
                user = User.objects.filter(
                    email__iexact=username_or_email
                ).first()

            if user is not None:
                authenticated_user = authenticate(
                    request,
                    username=user.username,
                    password=password
                )

                if authenticated_user is not None:
                    login(request, authenticated_user)
                    if request.POST.get('remember_me'):
                        # Stay logged in for 30 days
                        request.session.set_expiry(60 * 60 * 24 * 30)
                    else:
                        # Log out automatically when the browser closes
                        request.session.set_expiry(0)
                    return _post_auth_redirect(request, authenticated_user)

            messages.error(
                request,
                'Invalid username/email or password.'
            )
            return render(request, 'core/auth.html')

        # SIGNUP
        elif form_type == 'signup':
            full_name = request.POST.get('full_name', '').strip()
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip().lower()
            password1 = request.POST.get('password1', '')
            password2 = request.POST.get('password2', '')
            agree_terms = request.POST.get('agree_terms')

            if not agree_terms:
                messages.error(request, 'You must agree to the community terms.')

            elif password1 != password2:
                messages.error(request, 'Your passwords do not match.')

            elif User.objects.filter(username__iexact=username).exists():
                messages.error(request, 'That username is already taken.')

            elif User.objects.filter(email__iexact=email).exists():
                messages.error(request, 'An account with that email already exists.')

            else:
                try:
                    validate_password(password1)

                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password1
                    )

                    names = full_name.split(maxsplit=1)
                    user.first_name = names[0] if names else ''
                    user.last_name = names[1] if len(names) > 1 else ''
                    user.save()

                    login(request, user)
                    return redirect('dashboard')

                except ValidationError as errors:
                    for error in errors:
                        messages.error(request, error)

    return render(request, 'core/auth.html')


@require_GET
def check_username(request):
    # light rate limit: 60 checks a minute per visitor
    fwd = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = fwd.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '')
    key = f'unamechk:{ip}'
    hits = cache.get(key, 0)
    if hits >= 60:
        return JsonResponse({'ok': False, 'message': 'Slow down a little and try again.'}, status=429)
    cache.set(key, hits + 1, 60)

    username = (request.GET.get('username') or '').strip()
    if not _USERNAME_RE.match(username):
        return JsonResponse({'ok': False, 'message': 'Use 3 to 30 letters, numbers, dots, dashes or underscores.'})

    User = get_user_model()
    taken = User.objects.filter(username__iexact=username).exists()
    if taken:
        return JsonResponse({'ok': False, 'message': 'That username is taken.'})
    return JsonResponse({'ok': True, 'message': f'{username} is available.'})

@require_GET
def check_email(request):
    # stricter limit than usernames: 30 checks a minute per visitor
    fwd = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = fwd.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '')
    key = f'emailchk:{ip}'
    hits = cache.get(key, 0)
    if hits >= 30:
        return JsonResponse({'ok': False, 'message': 'Slow down a little and try again.'}, status=429)
    cache.set(key, hits + 1, 60)

    email = (request.GET.get('email') or '').strip()
    if not email or '@' not in email:
        return JsonResponse({'ok': False, 'message': 'Enter a valid email address.'})

    User = get_user_model()
    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({'ok': False, 'message': 'An account with this email already exists. Try logging in.'})
    return JsonResponse({'ok': True, 'message': 'Looks good.'})

def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    return render(request, 'core/dashboard.html', {          # keep the template path you already use
        'announcements': CommunityAnnouncement.objects.filter(is_published=True)[:3],
        'recent_posts': (CommunityPost.objects.select_related('author')
                         .annotate(like_total=Count('likes', distinct=True),
                                   comment_total=Count('comments', distinct=True))[:3]),
        'memories': MediaItem.objects.filter(media_type=MediaItem.IMAGE)[:10],
        'my_post_count': request.user.community_posts.count(),
    })


@login_required
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    return render(request, 'core/dashboard_profile.html', {
        'instagram_handles': user_profile.instagram_list,
    })


@login_required
def edit_profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    details_form = ProfileUpdateForm(user=request.user, profile=user_profile)
    password_form = StyledPasswordChangeForm(request.user)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        if form_type == 'details':
            details_form = ProfileUpdateForm(
                request.POST, user=request.user, profile=user_profile
            )
            if details_form.is_valid():
                details_form.save()
                messages.success(request, 'Your profile has been updated.')
                return redirect('edit_profile')

        elif form_type == 'password':
            password_form = StyledPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been changed.')
                return redirect('edit_profile')

    return render(request, 'core/dashboard_edit_profile.html', {
        'details_form': details_form,
        'password_form': password_form,
    })


def _back_to_poll(poll_id):
    return redirect(f"{reverse('polls')}#poll-{poll_id}")


@login_required
def polls_page(request):
    options_qs = PollOption.objects.annotate(n=Count('votes'))
    polls = (
        Poll.objects
        .annotate(voters=Count('votes__user', distinct=True))
        .prefetch_related(Prefetch('options', queryset=options_qs, to_attr='opts'))
        .order_by('-is_active', '-created_at')
    )

    my_votes = defaultdict(set)
    for poll_id, option_id in PollVote.objects.filter(user=request.user).values_list('poll_id', 'option_id'):
        my_votes[poll_id].add(option_id)

    # nomination tallies: pending ones only (approved ones become options with votes)
    tallies = defaultdict(list)
    rows = (
        Nomination.objects.filter(status=Nomination.Status.PENDING)
        .values('poll_id', 'nominee_key')
        .annotate(total=Count('id'), name=Max('nominee'))
        .order_by('-total', 'name')
    )
    for r in rows:
        tallies[r['poll_id']].append(r)

    my_keys = defaultdict(set)
    for poll_id, key in (
        Nomination.objects.filter(nominated_by=request.user)
        .exclude(status=Nomination.Status.REJECTED)
        .values_list('poll_id', 'nominee_key')
    ):
        my_keys[poll_id].add(key)

    member_names = sorted({
        (u.get_full_name().strip() or u.username)
        for u in User.objects.filter(is_active=True)
    })

    active_items = []
    closed_items = []

    for p in polls:
        chosen = my_votes.get(p.pk, set())
        for o in p.opts:
            o.percent = round(o.n * 100 / p.voters) if p.voters else 0
            o.mine = o.pk in chosen
        mine = my_keys.get(p.pk, set())
        tally = [dict(t, mine=t['nominee_key'] in mine) for t in tallies.get(p.pk, [])]

        is_nomination_phase = p.is_open and p.accepts_nominations
        is_voting_phase = p.is_open and not p.accepts_nominations

        item = {
            'poll': p,
            'options': p.opts,
            'has_voted': bool(chosen),
            'is_open': p.is_open,
            'is_nomination_phase': is_nomination_phase,
            'is_voting_phase': is_voting_phase,
            'can_nominate': is_nomination_phase,
            'tally': tally,
            'my_nomination_count': len(mine),
        }

        if p.is_open:
            active_items.append(item)
        else:
            closed_items.append(item)

    recent_closed_items = closed_items[:3]
    older_closed_items = closed_items[3:]

    base_template = (
        'dashboard/base.html'
        if is_dashboard_admin(request.user)
        else 'core/dashboard_base.html'
    )

    return render(request, 'core/polls.html', {
        'base_template': base_template,
        'active_items': active_items,
        'recent_closed_items': recent_closed_items,
        'older_closed_items': older_closed_items,
        'closed_total': len(closed_items),
        'open_count': len(active_items),
        'nomination_limit': MAX_NOMINATIONS_PER_USER,
        'member_names': member_names,
    })


@login_required
@require_POST
def poll_vote(request, poll_id):
    with transaction.atomic():
        poll = get_object_or_404(Poll.objects.select_for_update(), pk=poll_id)

        if not poll.is_open:
            messages.error(request, 'Voting on this poll has closed.')
        elif poll.accepts_nominations:
            messages.error(request, 'This poll is still in the nomination phase. Voting opens once finalists are locked.')
        elif PollVote.objects.filter(poll=poll, user=request.user).exists():
            messages.error(request, 'You have already voted on this poll.')
        else:
            ids = [i for i in request.POST.getlist('option') if i.isdigit()]
            if not poll.allow_multiple:
                ids = ids[:1]
            options = list(poll.options.filter(pk__in=ids))
            if not options:
                messages.error(request, 'Please choose an option before voting.')
            else:
                PollVote.objects.bulk_create(
                    [PollVote(poll=poll, option=o, user=request.user) for o in options]
                )
                messages.success(request, 'Your vote has been recorded. Thank you!')
    return _back_to_poll(poll_id)


@login_required
@require_POST
def poll_nominate(request, poll_id):
    nominee = ' '.join(request.POST.get('nominee', '').split())[:200]
    reason = request.POST.get('reason', '').strip()[:500]
    key = nominee_key(nominee)

    with transaction.atomic():
        poll = get_object_or_404(Poll.objects.select_for_update(), pk=poll_id)

        if not (poll.is_open and poll.accepts_nominations):
            messages.error(request, 'Nominations are closed for this poll.')
        elif not key:
            messages.error(request, 'Please enter a name to nominate.')
        elif poll.options.filter(text__iexact=nominee).exists():
            messages.error(request, f'"{nominee}" is already on the ballot. You can vote for them once voting opens.')
        else:
            mine = Nomination.objects.filter(poll=poll, nominated_by=request.user).exclude(
                status=Nomination.Status.REJECTED
            )
            if mine.filter(nominee_key=key).exists():
                messages.error(request, f'You have already nominated {nominee}.')
            elif Nomination.objects.filter(poll=poll, nominee_key=key, status=Nomination.Status.REJECTED).exists():
                messages.error(request, 'This nomination was not accepted by the admins.')
            elif mine.count() >= MAX_NOMINATIONS_PER_USER:
                messages.error(request, f'You can nominate up to {MAX_NOMINATIONS_PER_USER} people per poll.')
            else:
                existing = Nomination.objects.filter(poll=poll, nominee_key=key).first()
                display_name = existing.nominee if existing else nominee

                Nomination.objects.create(
                    poll=poll,
                    nominee=display_name,
                    reason=reason,
                    nominated_by=request.user,
                )

                pending_qs = Nomination.objects.filter(
                    poll=poll,
                    nominee_key=key,
                    status=Nomination.Status.PENDING,
                )

                if pending_qs.count() >= AUTO_APPROVE_NOMINATIONS:
                    option = poll.options.filter(text__iexact=display_name).first()
                    if not option:
                        option = PollOption.objects.create(poll=poll, text=display_name)

                    pending_qs.update(
                        option=option,
                        status=Nomination.Status.APPROVED,
                        reviewed_at=timezone.now(),
                    )
                    messages.success(
                        request,
                        f'{display_name} reached {AUTO_APPROVE_NOMINATIONS} nominations and was automatically added to the ballot!',
                    )
                else:
                    messages.success(request, f'You nominated {display_name}.')

    return _back_to_poll(poll_id)