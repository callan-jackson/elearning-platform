"""
Unit tests for API endpoints
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from django.urls import reverse
from courses.models import Course
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class UserAPITest(TestCase):
    """Test User API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123',
            role='student'
        )
        self.client.force_authenticate(user=self.user)
    
    def test_get_user_list(self):
        """Test retrieving user list"""
        response = self.client.get('/api/users')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_get_current_user(self):
        """Test getting current user profile"""
        response = self.client.get('/api/users/me')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'testuser')


class CourseAPITest(TestCase):
    """Test Course API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher1@test.com',
            password='testpass123',
            role='teacher'
        )
        
        self.student = User.objects.create_user(
            username='student1',
            email='student1@test.com',
            password='testpass123',
            role='student'
        )
        
        self.course = Course.objects.create(
            title='Test Course',
            slug='test-course',
            code='TEST101',
            description='Test description',
            teacher=self.teacher,
            credits=3,
            max_students=30,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timedelta(days=90)
        )
    
    def test_get_course_list(self):
        """Test retrieving course list"""
        self.client.force_authenticate(user=self.student)
        response = self.client.get('/api/courses')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_teacher_can_create_course(self):
        """Test teacher can create course via API"""
        self.client.force_authenticate(user=self.teacher)
        
        data = {
            'title': 'New Course',
            'code': 'NEW101',
            'description': 'New course description',
            'credits': 3,
            'max_students': 25,
            'start_date': timezone.now().date(),
            'end_date': timezone.now().date() + timedelta(days=90)
        }
        
        response = self.client.post('/api/courses', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Course.objects.filter(code='NEW101').exists())
    
    def test_student_cannot_create_course(self):
        """Test student cannot create course"""
        self.client.force_authenticate(user=self.student)
        
        data = {
            'title': 'Unauthorized Course',
            'code': 'UNAUTH101',
            'description': 'Should not be created',
            'credits': 3,
            'max_students': 25,
            'start_date': timezone.now().date(),
            'end_date': timezone.now().date() + timedelta(days=90)
        }
        
        response = self.client.post('/api/courses', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_course_enrollment_via_api(self):
        """Test enrolling in course via API"""
        self.client.force_authenticate(user=self.student)
        
        response = self.client.post('/api/courses/test-course/enroll')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            self.course.enrollments.filter(student=self.student).exists()
        )    