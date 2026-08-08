"""
URL routing for notifications
"""

from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.NotificationListView.as_view(), name='list'),
    path('<int:pk>/read/', views.mark_as_read, name='mark_as_read'),
    path('<int:pk>/delete/', views.delete_notification, name='delete'),
    path('mark-all-read/', views.mark_all_as_read, name='mark_all_as_read'),
    path('delete-all/', views.delete_all_notifications, name='delete_all'),
]