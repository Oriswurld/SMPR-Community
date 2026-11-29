from django.urls import path

from . import views

app_name = 'inbox_admin'

urlpatterns = [
    path('', views.admin_list, name='list'),
    path('<int:pk>/', views.admin_thread, name='thread'),
    path('<int:pk>/status/', views.admin_status, name='status'),
    path('<int:pk>/claim/', views.admin_claim, name='claim'),
]
