from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    # path('events/', views.events_page, name='events'),
    path('community/', views.community, name='community'),
    # path('gallery/', views.gallery, name='gallery'),
    path('auth/', views.auth_page, name='auth'),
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
    path('polls/<int:poll_id>/vote/', views.poll_vote, name='poll_vote'),
    path('polls/<int:poll_id>/nominate/', views.poll_nominate, name='poll_nominate'),
]
