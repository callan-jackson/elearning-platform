"""
Course management views - where most of my Django learning happened!

This file has all the logic for:
- Teachers creating and managing courses
- Students browsing and enrolling in courses
- File uploads for course materials
- The feedback system students use to rate courses

I used a mix of function-based and class-based views because different
functionality worked better with different approaches.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Avg, Count, Q
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView
)
import logging

from .models import Course, Enrollment, CourseMaterial, CourseFeedback, Assignment
from .forms import CourseForm, CourseMaterialForm, CourseFeedbackForm, AssignmentForm
from accounts.models import User

logger = logging.getLogger(__name__)


def is_teacher(user):
    """Helper function to check if user can do teacher stuff"""
    return user.is_authenticated and user.is_teacher


def is_student(user):
    """Check if user is a student"""
    return user.is_authenticated and user.is_student


class CourseListView(LoginRequiredMixin, ListView):
    """List all available courses"""
    
    model = Course
    template_name = 'courses/course_list.html'
    context_object_name = 'courses'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Course.objects.filter(is_active=True)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(code__icontains=search)
            )
        
        return queryset.select_related('teacher').annotate(
            avg_rating=Avg('feedback__rating'),
            current_enrollments=Count('enrollments', filter=Q(enrollments__is_active=True))
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add enrolled courses for students
        if self.request.user.is_student:
            context['enrolled_courses'] = Course.objects.filter(
                enrollments__student=self.request.user,
                enrollments__is_active=True
            ).values_list('id', flat=True)
        
        return context


class CourseDetailView(LoginRequiredMixin, DetailView):
    """Detailed view of a course"""
    
    model = Course
    template_name = 'courses/course_detail.html'
    context_object_name = 'course'
    slug_field = 'slug'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        
        # Check enrollment status
        if self.request.user.is_student:
            enrollment = Enrollment.objects.filter(
                student=self.request.user,
                course=course
            ).first()
            
            context['is_enrolled'] = enrollment and enrollment.is_active and not enrollment.is_blocked
            context['is_blocked'] = enrollment and enrollment.is_blocked
            
            # Check if student has already submitted feedback (only for active, non-blocked students)
            if context['is_enrolled']:
                context['has_feedback'] = CourseFeedback.objects.filter(
                    course=course,
                    student=self.request.user
                ).exists()
            else:
                context['has_feedback'] = False
        
        # Get course materials
        context['materials'] = course.materials.all()[:10]
        
        # Get course feedback
        context['feedback'] = course.feedback.select_related('student').all()[:5]
        context['avg_rating'] = course.feedback.aggregate(Avg('rating'))['rating__avg']
        
        # Get enrolled students (for teachers)
        if self.request.user.is_teacher and course.teacher == self.request.user:
            context['enrolled_students'] = Enrollment.objects.filter(
                course=course,
                is_active=True
            ).select_related('student')
        
        # Get assignments
        context['assignments'] = course.assignments.all()[:5]
        
        return context


class CourseCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Create a new course (teachers only)"""
    
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'
    
    def test_func(self):
        return self.request.user.is_teacher
    
    def form_valid(self, form):
        form.instance.teacher = self.request.user
        form.instance.slug = slugify(form.instance.title)
        
        # Handle slug uniqueness
        original_slug = form.instance.slug
        counter = 1
        while Course.objects.filter(slug=form.instance.slug).exists():
            form.instance.slug = f"{original_slug}-{counter}"
            counter += 1
        
        messages.success(self.request, 'Course created successfully!')
        logger.info(f"Course created: {form.instance.code} by {self.request.user.username}")
        
        return super().form_valid(form)


class CourseUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Update course details (teacher only)"""
    
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'
    slug_field = 'slug'
    
    def test_func(self):
        course = self.get_object()
        return self.request.user.is_teacher and course.teacher == self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, 'Course updated successfully!')
        return super().form_valid(form)


class CourseDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete course (teachers only)"""
    
    model = Course
    template_name = 'courses/course_confirm_delete.html'
    slug_field = 'slug'
    success_url = reverse_lazy('courses:list')
    
    def test_func(self):
        course = self.get_object()
        return self.request.user.is_teacher and course.teacher == self.request.user
    
    def delete(self, request, *args, **kwargs):
        course = self.get_object()
        messages.success(request, f'Course "{course.title}" has been deleted successfully!')
        return super().delete(request, *args, **kwargs)


@require_POST
@login_required
@user_passes_test(is_student)
def enroll_course(request, slug):
    """Enroll in a course (students only)"""
    
    course = get_object_or_404(Course, slug=slug)
    
    # Check if already enrolled first
    enrollment, created = Enrollment.objects.get_or_create(
        student=request.user,
        course=course,
        defaults={'is_active': False}  # Don't activate yet
    )
    
    # If this is an existing enrollment
    if not created:
        if enrollment.is_blocked:
            messages.error(request, 'You have been blocked from this course and cannot enroll.')
            return redirect('courses:detail', slug=slug)
        elif enrollment.is_active:
            messages.info(request, 'You are already enrolled in this course.')
            return redirect('courses:detail', slug=slug)
    
    # Check capacity before activating enrollment
    if course.is_full:
        messages.error(request, 'This course is full.')
        if created:
            enrollment.delete()  # Clean up if we just created it
        return redirect('courses:detail', slug=slug)
    
    # Activate the enrollment (either new or existing inactive)
    enrollment.is_active = True
    enrollment.save()
    
    if created:
        messages.success(request, f'Successfully enrolled in {course.title}!')
    else:
        messages.success(request, 'Successfully re-enrolled in the course!')
    
    # Add student to course chat room
    from chat.models import ChatRoom
    chat_room, room_created = ChatRoom.objects.get_or_create(
        course=course,
        defaults={
            'name': f"{course.code} - Discussion",
            'is_active': True
        }
    )
    
    # Add student as participant
    chat_room.participants.add(request.user)
    
    # Add teacher if not already added
    if not chat_room.participants.filter(id=course.teacher.id).exists():
        chat_room.participants.add(course.teacher)
    
    # Send notification to teacher (using Celery) - temporarily disabled
    # send_enrollment_notification.delay(enrollment.id)
    
    logger.info(f"Student {request.user.username} enrolled in {course.code}")
    
    return redirect('courses:detail', slug=slug)


@require_POST
@login_required
@user_passes_test(is_student)
def unenroll_course(request, slug):
    """Unenroll from a course"""
    
    course = get_object_or_404(Course, slug=slug)
    
    try:
        enrollment = Enrollment.objects.get(
            student=request.user,
            course=course
        )
        enrollment.is_active = False
        enrollment.save()
        messages.success(request, f'Successfully unenrolled from {course.title}')
    except Enrollment.DoesNotExist:
        messages.error(request, 'You are not enrolled in this course.')
    
    return redirect('courses:detail', slug=slug)


@login_required
@user_passes_test(is_teacher)
def upload_material(request, slug):
    """Upload course material (teachers only)"""
    
    course = get_object_or_404(Course, slug=slug, teacher=request.user)
    
    if request.method == 'POST':
        form = CourseMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.course = course
            material.uploaded_by = request.user
            material.save()
            
            # Create notifications for enrolled students
            from notifications.models import Notification
            enrolled_students = User.objects.filter(
                enrollments__course=course,
                enrollments__is_active=True,
                enrollments__is_blocked=False
            )
            
            for student in enrolled_students:
                Notification.objects.create(
                    recipient=student,
                    notification_type='material',
                    title=f'New material: {material.title}',
                    message=f'New {material.get_material_type_display().lower()} uploaded in {course.code}',
                    link=f'/courses/{course.slug}/'
                )
            
            messages.success(request, 'Material uploaded successfully!')
            return redirect('courses:detail', slug=slug)
    else:
        form = CourseMaterialForm()
    
    return render(request, 'courses/material_form.html', {
        'form': form,
        'course': course
    })


@login_required
def download_material(request, pk):
    """Hand out a course material file to people entitled to it"""

    material = get_object_or_404(CourseMaterial.objects.select_related('course'), pk=pk)
    course = material.course

    if course.teacher_id != request.user.pk:
        entitled = Enrollment.objects.filter(
            student=request.user,
            course=course,
            is_active=True,
            is_blocked=False
        ).exists()

        if not entitled:
            logger.warning(
                f"User {request.user.username} denied download of material {material.pk}"
            )
            raise PermissionDenied("You do not have access to this course material.")

    return redirect(material.file.url)


@require_POST
@login_required
@user_passes_test(is_teacher)
def block_student(request, slug, student_id):
    """Block/unblock a student from course (teachers only)"""
    
    course = get_object_or_404(Course, slug=slug, teacher=request.user)
    enrollment = get_object_or_404(
        Enrollment, 
        course=course, 
        student__id=student_id
    )
    
    enrollment.is_blocked = not enrollment.is_blocked
    
    if enrollment.is_blocked:
        enrollment.is_active = False
        try:
            from chat.models import ChatRoom
            chat_room = ChatRoom.objects.get(course=course)
            chat_room.participants.remove(enrollment.student)
        except ChatRoom.DoesNotExist:
            pass
    else:
        enrollment.is_active = True
        try:
            from chat.models import ChatRoom
            chat_room = ChatRoom.objects.get(course=course)
            chat_room.participants.add(enrollment.student)
        except ChatRoom.DoesNotExist:
            pass
    
    enrollment.save()
    
    action = "blocked" if enrollment.is_blocked else "unblocked"
    active_status = "and unenrolled" if enrollment.is_blocked else "and re-enrolled"
    messages.success(request, f'Student {enrollment.student.display_name} has been {action} {active_status}.')
    
    logger.info(f"Teacher {request.user.username} {action} student {enrollment.student.username} from {course.code}")
    
    return redirect('courses:detail', slug=slug)


class CourseFeedbackCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Leave feedback for a course (students only)"""
    
    model = CourseFeedback
    form_class = CourseFeedbackForm
    template_name = 'courses/feedback_form.html'
    
    def test_func(self):
        # Check if student is enrolled
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        return self.request.user.is_student and Enrollment.objects.filter(
            student=self.request.user,
            course=course,
            is_active=True
        ).exists()
    
    def dispatch(self, request, *args, **kwargs):
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        
        if request.user.is_authenticated:
            existing_feedback = CourseFeedback.objects.filter(
                course=course,
                student=request.user
            ).first()
            
            if existing_feedback:
                messages.info(request, 'You have already submitted feedback for this course. You can only submit feedback once per course.')
                return redirect('courses:detail', slug=course.slug)
        
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        from django.db import IntegrityError
        
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        form.instance.course = course
        form.instance.student = self.request.user
        
        try:
            messages.success(self.request, 'Thank you for your feedback!')
            return super().form_valid(form)
        except IntegrityError:
            messages.error(self.request, 'Unable to submit feedback. You have already provided feedback for this course.')
            return redirect('courses:detail', slug=course.slug)
        except Exception:
            messages.error(self.request, 'An error occurred while submitting your feedback. Please try again.')
            return redirect('courses:detail', slug=course.slug)
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.kwargs['slug']})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = get_object_or_404(Course, slug=self.kwargs['slug'])
        return context


class CourseFeedbackEditView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Edit existing feedback for a course (students only)"""
    
    model = CourseFeedback
    form_class = CourseFeedbackForm
    template_name = 'courses/feedback_form.html'
    
    def test_func(self):
        feedback = self.get_object()
        course = feedback.course
        return (self.request.user.is_student and 
                feedback.student == self.request.user and
                Enrollment.objects.filter(
                    student=self.request.user,
                    course=course,
                    is_active=True,
                    is_blocked=False
                ).exists())
    
    def get_object(self):
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        return get_object_or_404(
            CourseFeedback,
            course=course,
            student=self.request.user
        )
    
    def form_valid(self, form):
        messages.success(self.request, 'Your feedback has been updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.kwargs['slug']})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = self.get_object().course
        context['editing'] = True
        return context


class AssignmentCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Create an assignment (teachers only)"""
    
    model = Assignment
    form_class = AssignmentForm
    template_name = 'courses/assignment_form.html'
    
    def test_func(self):
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        return self.request.user.is_teacher and course.teacher == self.request.user
    
    def form_valid(self, form):
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        form.instance.course = course
        response = super().form_valid(form)
        
        # Create notifications for enrolled students
        from notifications.models import Notification
        enrolled_students = User.objects.filter(
            enrollments__course=course,
            enrollments__is_active=True,
            enrollments__is_blocked=False
        )
        
        for student in enrolled_students:
            Notification.objects.create(
                recipient=student,
                notification_type='assignment',
                title=f'New assignment: {form.instance.title}',
                message=f'New assignment posted in {course.code} - Due: {form.instance.due_date.strftime("%b %d, %Y")}',
                link=f'/courses/{course.slug}/'
            )
        
        messages.success(self.request, 'Assignment created successfully!')
        return response
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.kwargs['slug']})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = get_object_or_404(Course, slug=self.kwargs['slug'])
        return context


class AssignmentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Edit an assignment (teachers only)"""
    
    model = Assignment
    form_class = AssignmentForm
    template_name = 'courses/assignment_form.html'
    
    def test_func(self):
        assignment = self.get_object()
        return self.request.user.is_teacher and assignment.course.teacher == self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, 'Assignment updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.object.course.slug})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = self.get_object().course
        context['editing'] = True
        return context


class AssignmentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete an assignment (teachers only)"""
    
    model = Assignment
    template_name = 'courses/assignment_confirm_delete.html'
    
    def test_func(self):
        assignment = self.get_object()
        return self.request.user.is_teacher and assignment.course.teacher == self.request.user
    
    def get_success_url(self):
        messages.success(self.request, 'Assignment deleted successfully!')
        return reverse_lazy('courses:detail', kwargs={'slug': self.object.course.slug})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = self.get_object().course
        return context


class CourseMaterialUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Edit course material (teachers only)"""
    
    model = CourseMaterial
    form_class = CourseMaterialForm
    template_name = 'courses/material_form.html'
    
    def test_func(self):
        material = self.get_object()
        return self.request.user.is_teacher and material.course.teacher == self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, 'Material updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.object.course.slug})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = self.get_object().course
        context['editing'] = True
        return context


class CourseMaterialDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete course material (teachers only)"""
    
    model = CourseMaterial
    template_name = 'courses/material_confirm_delete.html'
    
    def test_func(self):
        material = self.get_object()
        return self.request.user.is_teacher and material.course.teacher == self.request.user
    
    def get_success_url(self):
        messages.success(self.request, 'Material deleted successfully!')
        return reverse_lazy('courses:detail', kwargs={'slug': self.object.course.slug})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['course'] = self.get_object().course
        return context