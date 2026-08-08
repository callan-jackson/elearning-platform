"""
Management command to create demo data for testing
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from courses.models import Course, Enrollment, CourseFeedback
from accounts.models import StatusUpdate
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Creates demo data for testing the application'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Create demo data even when DEBUG is False',
        )
    
    def handle(self, *args, **options):
        if not settings.DEBUG and not options['force']:
            raise CommandError(
                'Refusing to create demo accounts with DEBUG disabled. '
                'Re-run with --force if this really is a throwaway environment.'
            )
        
        self.stdout.write('Creating demo data...')
        
        # Create admin user
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'role': 'admin',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(self.style.SUCCESS('Created admin user: admin/admin123'))
        
        # Create teachers
        teachers = []
        for i in range(1, 4):
            teacher, created = User.objects.get_or_create(
                username=f'teacher{i}',
                defaults={
                    'email': f'teacher{i}@example.com',
                    'role': 'teacher',
                    'first_name': 'Teacher',
                    'last_name': f'{i}',
                    'bio': f'Experienced educator with expertise in subject {i}'
                }
            )
            if created:
                teacher.set_password('password123')
                teacher.save()
                self.stdout.write(self.style.SUCCESS(f'Created teacher: teacher{i}/password123'))
            teachers.append(teacher)
        
        # Create students
        students = []
        for i in range(1, 11):
            student, created = User.objects.get_or_create(
                username=f'student{i}',
                defaults={
                    'email': f'student{i}@example.com',
                    'role': 'student',
                    'first_name': 'Student',
                    'last_name': f'{i}',
                    'bio': 'Enthusiastic learner interested in various subjects'
                }
            )
            if created:
                student.set_password('password123')
                student.save()
                self.stdout.write(self.style.SUCCESS(f'Created student: student{i}/password123'))
            students.append(student)
        
        # Create courses
        course_data = [
            ('CS101', 'Introduction to Computer Science', 'Learn the fundamentals of programming'),
            ('WEB201', 'Advanced Web Development', 'Master modern web technologies'),
            ('DATA301', 'Data Science Fundamentals', 'Introduction to data analysis and machine learning'),
            ('MATH101', 'Calculus I', 'Differential and integral calculus'),
            ('ENG101', 'Academic Writing', 'Improve your academic writing skills'),
            ('BUS201', 'Business Management', 'Principles of modern business management'),
        ]
        
        courses = []
        for i, (code, title, description) in enumerate(course_data):
            teacher = teachers[i % len(teachers)]
            course, created = Course.objects.get_or_create(
                code=code,
                defaults={
                    'title': title,
                    'slug': code.lower(),
                    'description': description,
                    'teacher': teacher,
                    'credits': random.randint(3, 4),
                    'max_students': random.randint(20, 40),
                    'start_date': timezone.now().date(),
                    'end_date': timezone.now().date() + timedelta(days=90)
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created course: {code}'))
            courses.append(course)
        
        # Create enrollments
        for student in students[:7]:  # First 7 students
            courses_to_enroll = random.sample(courses, random.randint(2, 4))
            for course in courses_to_enroll:
                enrollment, created = Enrollment.objects.get_or_create(
                    student=student,
                    course=course,
                    defaults={'is_active': True}
                )
                if created:
                    self.stdout.write(f'Enrolled {student.username} in {course.code}')
        
        # Create some feedback
        for enrollment in Enrollment.objects.filter(is_active=True)[:10]:
            feedback, created = CourseFeedback.objects.get_or_create(
                course=enrollment.course,
                student=enrollment.student,
                defaults={
                    'rating': random.randint(3, 5),
                    'comment': 'Great course! Very informative and well-structured.'
                }
            )
        
        # Create status updates
        for user in User.objects.all()[:10]:
            for i in range(random.randint(1, 3)):
                StatusUpdate.objects.create(
                    user=user,
                    content=f'Status update {i+1} from {user.username}',
                    is_public=random.choice([True, False])
                )
        
        self.stdout.write(self.style.SUCCESS('Demo data created successfully!'))