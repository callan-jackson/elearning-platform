"""
Management command to create chat rooms for existing courses
"""

from django.core.management.base import BaseCommand
from courses.models import Course, Enrollment
from chat.models import ChatRoom
from accounts.models import User


class Command(BaseCommand):
    help = 'Creates chat rooms for existing courses with enrollments'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating chat rooms for courses...')
        
        created_count = 0
        
        # Get all active courses that have enrollments
        courses_with_enrollments = Course.objects.filter(
            is_active=True,
            enrollments__is_active=True
        ).distinct()
        
        for course in courses_with_enrollments:
            # Create or get chat room for this course
            room, created = ChatRoom.objects.get_or_create(
                course=course,
                defaults={
                    'name': f"{course.code} - Discussion",
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created chat room: {room.name}'))
                created_count += 1
                
                # Add teacher as participant
                room.participants.add(course.teacher)
                
                # Add all enrolled students as participants
                enrolled_students = User.objects.filter(
                    enrollments__course=course,
                    enrollments__is_active=True,
                    enrollments__is_blocked=False
                )
                
                for student in enrolled_students:
                    room.participants.add(student)
                
                self.stdout.write(f'  Added {enrolled_students.count() + 1} participants')
            else:
                self.stdout.write(f'Chat room already exists: {room.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_count} new chat rooms'
            )
        )