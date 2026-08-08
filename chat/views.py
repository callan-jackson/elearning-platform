"""
Views for chat functionality
"""

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.views.generic import ListView
from django.db.models import Q

from .models import ChatRoom
from courses.models import Course, Enrollment


class ChatRoomListView(LoginRequiredMixin, ListView):
    """List available chat rooms"""
    
    model = ChatRoom
    template_name = 'chat/room_list.html'
    context_object_name = 'rooms'
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_teacher:
            # Teachers see rooms for their courses
            return ChatRoom.objects.filter(
                Q(course__teacher=user) | Q(participants=user)
            ).distinct()
        else:
            # Students see rooms for enrolled courses
            enrolled_courses = Course.objects.filter(
                enrollments__student=user,
                enrollments__is_active=True
            )
            return ChatRoom.objects.filter(
                Q(course__in=enrolled_courses) | Q(participants=user)
            ).distinct()


@login_required
def chat_room(request, room_id):
    """Chat room view"""
    
    room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check access permission
    user = request.user
    if room.course:
        if user.is_teacher:
            if room.course.teacher != user:
                messages.error(request, f"You don't have permission to access the chat for {room.course.code}. Only the course teacher can access this chat room.")
                return redirect('chat:room_list')
        else:
            enrollment = Enrollment.objects.filter(
                student=user,
                course=room.course
            ).first()
            
            if not enrollment:
                messages.error(request, f"You cannot join the chat for {room.course.code} because you are not enrolled in this course.")
                return redirect('chat:room_list')
            elif enrollment.is_blocked:
                messages.error(request, f"You cannot join the chat for {room.course.code} because you have been blocked from this course.")
                return redirect('chat:room_list')
            elif not enrollment.is_active:
                messages.error(request, f"You cannot join the chat for {room.course.code} because your enrollment is no longer active.")
                return redirect('chat:room_list')
    else:
        # Rooms without a course are private groups - you have to be a member already
        if not room.participants.filter(id=user.id).exists():
            messages.error(request, "You do not have access to this chat room.")
            return redirect('chat:room_list')
    
    # Course members join the room the first time they open it
    if not room.participants.filter(id=user.id).exists():
        room.participants.add(user)
    
    # Get recent messages
    chat_messages = room.messages.select_related('sender').order_by('-timestamp')[:50]
    chat_messages = reversed(chat_messages)  # Show oldest first
    
    # Get participants
    participants = room.participants.all()
    
    return render(request, 'chat/room.html', {
        'room': room,
        'messages': chat_messages,
        'participants': participants
    })


@require_POST
@login_required
def create_course_room(request, course_slug):
    """Create a chat room for a course"""
    
    course = get_object_or_404(Course, slug=course_slug)
    
    # Check if user is the teacher
    if request.user != course.teacher:
        return redirect('courses:detail', slug=course_slug)
    
    # Create or get existing room
    room, created = ChatRoom.objects.get_or_create(
        course=course,
        defaults={'name': f"{course.code} - Discussion"}
    )
    
    return redirect('chat:room', room_id=room.id)