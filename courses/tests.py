"""
Unit tests for courses app
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Course, CourseFeedback, Enrollment

User = get_user_model()


class CourseModelTest(TestCase):
    """Test Course model"""
    
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='teacher1',
            password='testpass123',
            role='teacher'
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
    
    def test_course_creation(self):
        """Test course is created correctly"""
        self.assertEqual(self.course.title, 'Test Course')
        self.assertEqual(self.course.teacher, self.teacher)
        self.assertEqual(self.course.enrolled_count, 0)
        self.assertFalse(self.course.is_full)
    
    def test_course_str(self):
        """Test course string representation"""
        self.assertEqual(str(self.course), 'TEST101: Test Course')


class EnrollmentTest(TestCase):
    """Test enrollment functionality"""
    
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher1@courses.com',
            password='testpass123',
            role='teacher'
        )
        
        self.student = User.objects.create_user(
            username='student1',
            email='student1@courses.com',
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
        
        self.client = Client()
    
    def test_student_enrollment(self):
        """Test student can enroll in course"""
        self.client.login(username='student1', password='testpass123')
        
        response = self.client.post(
            reverse('courses:enroll', kwargs={'slug': 'test-course'}),
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course,
                is_active=True
            ).exists()
        )
    
    def test_teacher_cannot_enroll(self):
        """Test teacher cannot enroll in courses"""
        self.client.login(username='teacher1', password='testpass123')
        
        response = self.client.post(
            reverse('courses:enroll', kwargs={'slug': 'test-course'}),
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Enrollment.objects.filter(
                student=self.teacher,
                course=self.course
            ).exists()
        )


class CourseFeedbackTest(TestCase):
    """Test course feedback"""
    
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher1@courses.com',
            password='testpass123',
            role='teacher'
        )
        
        self.student = User.objects.create_user(
            username='student1',
            email='student1@courses.com',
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
        
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            is_active=True
        )
        
        self.client = Client()
    
    def test_student_can_leave_feedback(self):
        """Test enrolled student can leave feedback"""
        self.client.login(username='student1', password='testpass123')
        
        response = self.client.post(
            reverse('courses:feedback', kwargs={'slug': 'test-course'}),
            {
                'rating': 5,
                'comment': 'Great course!'
            },
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            CourseFeedback.objects.filter(
                student=self.student,
                course=self.course,
                rating=5
            ).exists()
        )