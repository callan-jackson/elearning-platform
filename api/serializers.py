"""
REST API serializers
Implements Django REST Framework patterns from lectures
"""

from rest_framework import serializers

from accounts.models import StatusUpdate, User
from courses.models import Course, CourseFeedback, Enrollment


class UserSerializer(serializers.ModelSerializer):
    """User serializer with nested relationships"""
    
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    courses_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'role', 
                 'bio', 'avatar', 'created_at', 'courses_count']
        read_only_fields = ['id', 'created_at']
    
    def get_fields(self):
        """Email is only visible to the user themselves and to teachers"""
        fields = super().get_fields()

        request = self.context.get('request')
        viewer = getattr(request, 'user', None)

        if not (viewer and viewer.is_authenticated and viewer.is_teacher):
            instance = self.instance
            if isinstance(instance, User) and viewer == instance:
                return fields
            fields.pop('email', None)

        return fields

    def get_courses_count(self, obj):
        if obj.is_teacher:
            return obj.taught_courses.count()
        return obj.enrollments.filter(is_active=True).count()


class StatusUpdateSerializer(serializers.ModelSerializer):
    """Status update serializer"""
    
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = StatusUpdate
        fields = ['id', 'user', 'content', 'is_public', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class CourseSerializer(serializers.ModelSerializer):
    """Course serializer with enrollment info"""
    
    teacher = UserSerializer(read_only=True)
    enrolled_count = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = ['id', 'title', 'slug', 'code', 'description', 
                 'teacher', 'credits', 'max_students', 'enrolled_count',
                 'is_enrolled', 'start_date', 'end_date', 'created_at']
        read_only_fields = ['id', 'slug', 'created_at']
    
    def get_enrolled_count(self, obj):
        """Get count of active enrollments for this course"""
        return obj.enrollments.filter(is_active=True).count()
    
    def get_is_enrolled(self, obj):
        """Check if current user is enrolled in this course"""
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.is_student:
            return Enrollment.objects.filter(
                student=request.user,
                course=obj,
                is_active=True
            ).exists()
        return False


class EnrollmentSerializer(serializers.ModelSerializer):
    """Enrollment serializer"""
    
    student = UserSerializer(read_only=True)
    course = CourseSerializer(read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'course', 'enrolled_at', 
                 'is_active', 'is_blocked', 'grade']
        read_only_fields = ['id', 'enrolled_at']


class CourseFeedbackSerializer(serializers.ModelSerializer):
    """Course feedback serializer"""
    
    student = UserSerializer(read_only=True)
    
    class Meta:
        model = CourseFeedback
        fields = ['id', 'student', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'student', 'created_at']