from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_list, name='list'),
    path('feed/', views.feed, name='feed'),
    path('read-all/', views.mark_all_read, name='read_all'),
    path('<int:pk>/open/', views.open_one, name='open'),
]
