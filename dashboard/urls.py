from django.urls import path
from . import views as v

app_name = 'dashboard'

urlpatterns = [
    path('', v.DashboardHome.as_view(), name='home'),

    # fr members
    path('members/', v.MemberList.as_view(), name='member_list'),
    path('members/<int:pk>/', v.MemberDetail.as_view(), name='member_detail'),
    path('members/<int:pk>/edit/', v.MemberEdit.as_view(), name='member_edit'),
    path('members/<int:pk>/suspend/', v.MemberSuspendToggle.as_view(), name='member_suspend'),
    path('members/<int:pk>/admin/', v.MemberAdminToggle.as_view(), name='member_admin'),

    # fr events
    path('events/', v.EventList.as_view(), name='event_list'),
    path('events/new/', v.EventCreate.as_view(), name='event_create'),
    path('events/<int:pk>/edit/', v.EventUpdate.as_view(), name='event_update'),
    path('events/<int:pk>/delete/', v.EventDelete.as_view(), name='event_delete'),
    path('events/<int:pk>/publish/', v.EventPublishToggle.as_view(), name='event_publish'),
    path('events/<int:pk>/attendees/', v.EventAttendees.as_view(), name='event_attendees'),
    path('events/<int:pk>/attendees.csv', v.EventAttendeesCSV.as_view(), name='event_attendees_csv'),
    path('registrations/<int:pk>/mark/', v.RegistrationMark.as_view(), name='registration_mark'),

    #fr announcements
    path('community/', v.CommunityAdmin.as_view(), name='community'),
    path('community/post/', v.CommunityPostCreate.as_view(), name='community_post_create'),
    path('announcements/', v.CommunityAdmin.as_view(), name='announcement_list'),
    path('announcements/new/', v.AnnouncementCreate.as_view(), name='announcement_create'),
    path('announcements/<int:pk>/edit/', v.AnnouncementUpdate.as_view(), name='announcement_update'),
    path('announcements/<int:pk>/delete/', v.AnnouncementDelete.as_view(), name='announcement_delete'),
    path('announcements/<int:pk>/pin/', v.AnnouncementPinToggle.as_view(), name='announcement_pin'),
    path('announcements/<int:pk>/publish/', v.AnnouncementPublishToggle.as_view(), name='announcement_publish'),

    # fr gallery
    path('gallery/', v.MediaList.as_view(), name='media_list'),
    path('gallery/upload/', v.MediaUpload.as_view(), name='media_upload'),
    path('gallery/bulk/', v.MediaBulkAction.as_view(), name='media_bulk'),
    path('gallery/<int:pk>/edit/', v.MediaUpdate.as_view(), name='media_update'),
    path('gallery/<int:pk>/delete/', v.MediaDelete.as_view(), name='media_delete'),
    path('gallery/albums/', v.AlbumList.as_view(), name='album_list'),
    path('gallery/albums/new/', v.AlbumCreate.as_view(), name='album_create'),
    path('gallery/albums/<int:pk>/edit/', v.AlbumUpdate.as_view(), name='album_update'),
    path('gallery/albums/<int:pk>/delete/', v.AlbumDelete.as_view(), name='album_delete'),
    path('gallery/categories/', v.CategoryList.as_view(), name='category_list'),
    path('gallery/categories/new/', v.CategoryCreate.as_view(), name='category_create'),
    path('gallery/categories/<int:pk>/edit/', v.CategoryUpdate.as_view(), name='category_update'),
    path('gallery/categories/<int:pk>/delete/', v.CategoryDelete.as_view(), name='category_delete'),
    path('gallery/preview/', v.GalleryPreview.as_view(), name='gallery_preview'),
    # fr polls
    path('polls/', v.PollList.as_view(), name='poll_list'),
    path('polls/new/', v.PollCreate.as_view(), name='poll_create'),
    path('polls/<int:pk>/', v.PollResults.as_view(), name='poll_results'),
    path('polls/<int:pk>/edit/', v.PollUpdate.as_view(), name='poll_update'),
    path('polls/<int:pk>/delete/', v.PollDelete.as_view(), name='poll_delete'),
    path('polls/<int:pk>/toggle/', v.PollActiveToggle.as_view(), name='poll_toggle'),
    path('polls/<int:pk>/toggle/', v.PollActiveToggle.as_view(), name='poll_toggle'),
    path('polls/<int:pk>/nominations-toggle/', v.PollNominationsToggle.as_view(), name='poll_nominations_toggle'),
    path('polls/<int:pk>/publish/', v.PollPublishToggle.as_view(), name='poll_publish_toggle'),
    #fr nominations
    path('nominations/', v.NominationList.as_view(), name='nomination_list'),
    path('nominations/<int:pk>/approve/', v.NominationApprove.as_view(), name='nomination_approve'),
    path('nominations/<int:pk>/reject/', v.NominationReject.as_view(), name='nomination_reject'),

    # fr posts & comments
    path('posts/', v.PostList.as_view(), name='post_list'),
    path('posts/<int:pk>/', v.PostDetail.as_view(), name='post_detail'),
    path('posts/<int:pk>/delete/', v.PostDelete.as_view(), name='post_delete'),
    path('comments/', v.CommentList.as_view(), name='comment_list'),
    path('comments/<int:pk>/delete/', v.CommentDelete.as_view(), name='comment_delete'),

    path('activity/', v.ActionLogList.as_view(), name='logs'),
]