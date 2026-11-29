from django.urls import path

from . import views

app_name = 'inbox'

urlpatterns = [
    path('', views.member_list, name='list'),
    path('new/', views.member_new, name='new'),
    path('<int:pk>/', views.member_thread, name='thread'),
]
