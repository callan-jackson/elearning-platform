"""
Management command to setup user profiles with names and avatars
"""

import os
from django.core.management.base import BaseCommand
from django.conf import settings
from accounts.models import User


class Command(BaseCommand):
    help = 'Setup user profiles with proper names and profile pictures'

    def handle(self, *args, **options):
        # Profile data with realistic names
        student_profiles = [
            {
                'username': 'student1',
                'first_name': 'Michael',
                'last_name': 'Johnson',
                'bio': 'Computer Science student passionate about web development and machine learning.',
                'avatar': 'avatars/Student_1.png'
            },
            {
                'username': 'student2', 
                'first_name': 'Emily',
                'last_name': 'Chen',
                'bio': 'Software Engineering student with interests in mobile app development and cybersecurity.',
                'avatar': 'avatars/Student_2.png'
            },
            {
                'username': 'student3',
                'first_name': 'David',
                'last_name': 'Williams',
                'bio': 'Data Science student exploring artificial intelligence and statistical analysis.',
                'avatar': 'avatars/Student_3.png'
            },
            {
                'username': 'student4',
                'first_name': 'Sarah',
                'last_name': 'Martinez',
                'bio': 'Information Technology student focused on network security and cloud computing.',
                'avatar': 'avatars/Student_4.png'
            },
            {
                'username': 'student5',
                'first_name': 'Ryan',
                'last_name': 'Thompson',
                'bio': 'Computer Engineering student interested in embedded systems and IoT development.',
                'avatar': 'avatars/Student_5.png'
            },
            {
                'username': 'student6',
                'first_name': 'Jessica',
                'last_name': 'Anderson',
                'bio': 'Game Development student passionate about creating immersive gaming experiences.',
                'avatar': 'avatars/Student_6.png'
            }
        ]

        teacher_profiles = [
            {
                'username': 'teacher1',
                'first_name': 'Dr. Robert',
                'last_name': 'Thompson',
                'bio': 'Professor of Computer Science with 15 years of experience in software engineering and database systems. Published researcher in distributed computing.',
                'avatar': 'avatars/Teacher_1.png'
            },
            {
                'username': 'teacher2',
                'first_name': 'Prof. Michael',
                'last_name': 'Rodriguez',
                'bio': 'Associate Professor of Data Science specializing in machine learning and artificial intelligence. Former industry consultant for Fortune 500 companies.',
                'avatar': 'avatars/Teacher_2.png'
            },
            {
                'username': 'teacher3',
                'first_name': 'Dr. Sarah',
                'last_name': 'Foster',
                'bio': 'Senior Lecturer in Web Development and Software Architecture. Expert in modern JavaScript frameworks and cloud-native applications.',
                'avatar': 'avatars/Teacher_3.png'
            }
        ]

        # Update students
        updated_students = 0
        for profile_data in student_profiles:
            try:
                user = User.objects.get(username=profile_data['username'])
                user.first_name = profile_data['first_name']
                user.last_name = profile_data['last_name'] 
                user.bio = profile_data['bio']
                user.avatar = profile_data['avatar']
                user.save()
                updated_students += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Updated student: {user.username} -> {user.get_full_name()}'
                    )
                )
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f'Student user not found: {profile_data["username"]}')
                )

        # Update teachers
        updated_teachers = 0
        for profile_data in teacher_profiles:
            try:
                user = User.objects.get(username=profile_data['username'])
                user.first_name = profile_data['first_name']
                user.last_name = profile_data['last_name']
                user.bio = profile_data['bio']
                user.avatar = profile_data['avatar']
                user.save()
                updated_teachers += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Updated teacher: {user.username} -> {user.get_full_name()}'
                    )
                )
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f'Teacher user not found: {profile_data["username"]}')
                )

        # Update admin user (remove name and avatar)
        try:
            admin_user = User.objects.get(username='admin')
            admin_user.first_name = ''
            admin_user.last_name = ''
            admin_user.bio = ''
            admin_user.avatar = ''  # Remove avatar
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(f'Updated admin: removed name and avatar')
            )
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING('Admin user not found'))
        
        # Delete extra student accounts (7-10)
        extra_students = ['student7', 'student8', 'student9', 'student10']
        deleted_count = 0
        for username in extra_students:
            try:
                user = User.objects.get(username=username)
                user.delete()
                deleted_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Deleted extra student: {username}')
                )
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f'Extra student not found: {username}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Profile setup complete! Updated {updated_students} students and {updated_teachers} teachers. Deleted {deleted_count} extra students.'
            )
        )