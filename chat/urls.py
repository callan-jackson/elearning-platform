"""
URL routing for chat app
"""

from django.urls import path

from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.ChatRoomListView.as_view(), name='room_list'),
    path('room/<uuid:room_id>/', views.chat_room, name='room'),
    path('create/<slug:course_slug>/', views.create_course_room, name='create_room'),
]