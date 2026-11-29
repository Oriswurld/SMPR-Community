# from django.urls import path
# from . import views

# urlpatterns = [
#     path('', views.events, name='events'),
# ]
from django.urls import path
from . import views

urlpatterns = [
    path('', views.events_page, name='events'),
    path('<int:pk>/register/', views.event_register, name='event_register'),
    path('<int:pk>/cancel/', views.event_cancel, name='event_cancel'),
]