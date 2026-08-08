"""
My REST API implementation - the part I'm most proud of!

This was challenging because I had to learn Django REST Framework on top of
regular Django. But once I got the hang of serializers and viewsets, it became
really powerful. The automatic API documentation with Swagger is pretty cool too.

I followed REST principles:
- GET for reading data
- POST for creating new stuff  
- PUT/PATCH for updates
- DELETE for removing things
- Proper HTTP status codes (200, 201, 404, etc.)
"""

from django.db.models import Avg, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from accounts.models import StatusUpdate, User
from courses.models import Course, CourseFeedback, Enrollment

from .permissions import IsOwnerOrReadOnly, IsTeacherOrReadOnly
from .serializers import (
    CourseFeedbackSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    StatusUpdateSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """
    User API endpoints - read-only because I didn't want people editing others' profiles!
    
    This lets you:
    - Get a list of all users (with search and filtering)
    - Get details about a specific user
    - Get your own profile via /api/users/me/
    - See what courses a user is enrolled in/teaching
    
    I made it read-only (ReadOnlyModelViewSet) because user registration
    happens through the web interface, not the API. This is more secure
    and matches how most real apps work.
    
    The /me/ endpoint is super useful - returns the current user's info
    without needing to know their user ID.
    """
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['role']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering_fields = ['created_at', 'username']

    def get_queryset(self):
        queryset = super().get_queryset()

        # Only teachers get to browse the full directory
        if self.action == 'list' and not self.request.user.is_teacher:
            return queryset.filter(pk=self.request.user.pk)

        return queryset

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Special endpoint that returns info about whoever is currently logged in.
        
        This is really handy for frontend apps - they can call /api/users/me/
        to get the current user's data without having to store the user ID.
        
        Returns all the user's profile info plus some calculated fields
        like how many courses they're enrolled in.
        """
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def courses(self, request, pk=None):
        """Get user's courses"""
        user = self.get_object()
        
        if user.is_teacher:
            courses = Course.objects.filter(teacher=user)
        else:
            courses = Course.objects.filter(
                enrollments__student=user,
                enrollments__is_active=True
            )
        
        serializer = CourseSerializer(courses, many=True, context={'request': request})
        return Response(serializer.data)


class StatusUpdateViewSet(viewsets.ModelViewSet):
    """
    API endpoint for status updates
    Users can only edit their own updates
    """
    
    queryset = StatusUpdate.objects.all()
    serializer_class = StatusUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['user', 'is_public']
    ordering_fields = ['created_at']
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter based on privacy settings
        if not self.request.user.is_authenticated:
            return queryset.filter(is_public=True)
        
        # Users can see their own private updates
        return queryset.filter(
            Q(is_public=True) | 
            Q(user=self.request.user)
        )


class CourseViewSet(viewsets.ModelViewSet):
    """
    API endpoint for courses
    Teachers can create/edit their courses
    """
    
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['title', 'code', 'description']
    ordering_fields = ['created_at', 'title', 'start_date']
    lookup_field = 'slug'
    
    def get_queryset(self):
        """Get optimized queryset for courses"""
        queryset = super().get_queryset()
        return queryset.select_related('teacher').prefetch_related('enrollments')
    
    def perform_create(self, serializer):
        serializer.save(teacher=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def enroll(self, request, slug=None):
        """
        Let students enroll in courses via the API.
        
        I had to override the permission classes here because the main CourseViewSet
        only lets teachers do POST requests, but students need to be able to enroll!
        
        This handles all the enrollment logic:
        - Check if user is a student (teachers can't enroll)
        - Check if course isn't full
        - Create enrollment record or reactivate existing one
        """
        course = self.get_object()
        
        # Only students can enroll in courses - teachers teach them!
        if not request.user.is_student:
            return Response(
                {'error': 'Only students can enroll'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if course has hit its enrollment limit
        if course.is_full:
            return Response(
                {'error': 'Course is full'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment, created = Enrollment.objects.get_or_create(
            student=request.user,
            course=course,
            defaults={'is_active': True}
        )
        
        if not created and enrollment.is_active:
            return Response(
                {'error': 'Already enrolled'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not created:
            enrollment.is_active = True
            enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def feedback(self, request, slug=None):
        """Get course feedback"""
        course = self.get_object()
        feedback = CourseFeedback.objects.filter(course=course)
        serializer = CourseFeedbackSerializer(feedback, many=True)
        
        # Add average rating
        avg_rating = feedback.aggregate(Avg('rating'))['rating__avg']
        
        return Response({
            'average_rating': avg_rating,
            'feedback_count': feedback.count(),
            'feedback': serializer.data
        })


class EnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for enrollments
    Read-only access to enrollment data
    """
    
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['student', 'course', 'is_active']
    ordering_fields = ['enrolled_at']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        # Students see only their enrollments
        if user.is_student:
            return queryset.filter(student=user)
        
        # Teachers see enrollments for their courses
        if user.is_teacher:
            return queryset.filter(course__teacher=user)
        
        return queryset.none()