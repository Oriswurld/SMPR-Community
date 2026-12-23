from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    # path('events/', views.events_page, name='events'),
    path('community/', views.community, name='community'),
    # path('gallery/', views.gallery, name='gallery'),
    path('auth/', views.auth_page, name='auth'),
    path('auth/check-username/', views.check_username, name='check_username'),
    path('auth/check-email/', views.check_email, name='check_email'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path( 'community/post/create/', views.create_community_post,name='create_community_post'),
    path('discussions/', views.discussions, name='discussions'),
    path('profile/', views.profile, name='profile'),
    path('discussions/post/<int:post_id>/like/',views.toggle_post_like,name='toggle_post_like'),
    path('discussions/post/<int:post_id>/comment/', views.create_community_comment,name='create_community_comment'),
    path('discussions/comment/<int:comment_id>/edit/',views.edit_community_comment,name='edit_community_comment'),
    path('discussions/comment/<int:comment_id>/delete/',views.delete_community_comment,name='delete_community_comment'),
    path('discussions/post/<int:post_id>/comments/load/',views.load_more_comments,name='load_more_comments'),
    path('dashboard/profile/edit/', views.edit_profile, name='edit_profile'),
    path('polls/', views.polls_page, name='polls'),
    path('polls/<int:pk>/results/', views.poll_public_results, name='poll_public_results'),
    path('polls/<int:poll_id>/vote/', views.poll_vote, name='poll_vote'),
    path('polls/<int:poll_id>/nominate/', views.poll_nominate, name='poll_nominate'),
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='core/password_reset.html',
        email_template_name='core/emails/password_reset_email.txt',
        subject_template_name='core/emails/password_reset_subject.txt',
        success_url=reverse_lazy('password_reset_done'),
    ), name='password_reset'),

    path('password-reset/sent/', auth_views.PasswordResetDoneView.as_view(
        template_name='core/password_reset_done.html',
    ), name='password_reset_done'),

    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='core/password_reset_confirm.html',
        success_url=reverse_lazy('password_reset_complete'),
    ), name='password_reset_confirm'),

    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='core/password_reset_complete.html',
    ), name='password_reset_complete'),

    path('membership/', views.membership, name='membership'),
    path('membership/checkout/', views.membership_checkout, name='membership_checkout'),
    path('membership/pay/', views.membership_pay, name='membership_pay'),
    path('membership/return/', views.membership_return, name='membership_return'),
    path('webhooks/bachs/', views.bachs_webhook, name='bachs_webhook'),

]
