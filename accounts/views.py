"""
Django views implementing comprehensive authentication and user management.

This module provides a complete user management system following Django best
practices for security, authentication, and authorization. Implements role-based
access control, user dashboards, profile management, and social features.

Key Features:
    - Secure user registration with role selection (student/teacher)
    - Role-based dashboards with personalized content
    - User profile management with avatar support
    - Social features (following/followers, status updates)
    - Search functionality with filtering and pagination
    - Activity tracking and logging

Security Features:
    - LoginRequiredMixin for protected views
    - UserPassesTestMixin for role-based restrictions
    - CSRF protection on all forms
    - Proper error handling and logging
    - Session management and authentication

Views:
    - SignUpView: User registration with role selection
    - UserDashboardView: Personalized dashboard based on user role
    - ProfileUpdateView: User profile editing with validation
    - StatusUpdateView: CRUD operations for status updates
    - UserSearchView: Advanced user search with filtering
    - FollowToggleView: Social following functionality
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView, DetailView, UpdateView, ListView, DeleteView
)
import logging

from .forms import (
    CustomUserCreationForm, UserProfileForm, 
    StatusUpdateForm, UserSearchForm
)
from .models import User, StatusUpdate, UserConnection

logger = logging.getLogger(__name__)


class SignUpView(CreateView):
    """
    User registration view implementing secure account creation with role selection.
    
    Provides a comprehensive registration system allowing users to create accounts
    with role-based access (student or teacher). Includes proper form validation,
    success messaging, and activity logging for security monitoring.
    
    Features:
        - Role selection during registration (student/teacher roles)
        - CustomUserCreationForm with enhanced validation
        - Success messaging for user feedback
        - Activity logging for administrative monitoring
        - Automatic redirect to login after successful registration
    
    Security Considerations:
        - Form validation prevents malicious input
        - Logging tracks registration attempts
        - Success URL prevents redirect vulnerabilities
        - CSRF protection through Django forms
    
    Template: accounts/signup.html
    Form: CustomUserCreationForm
    Success URL: accounts:login
    """
    
    form_class = CustomUserCreationForm
    template_name = 'accounts/signup.html'
    success_url = reverse_lazy('accounts:login')
    
    def form_valid(self, form):
        """
        Process valid registration form and perform post-registration tasks.
        
        Args:
            form: Validated CustomUserCreationForm instance
        
        Returns:
            HttpResponseRedirect: Redirect to success URL after registration
        
        Post-Registration Actions:
            1. Create user account using parent form_valid method
            2. Display success message to user
            3. Log registration event for monitoring
            4. Redirect to login page
        
        Security Features:
            - Logging includes username and role for audit trails
            - Success message confirms account creation
            - No automatic login to ensure password confirmation
        """
        response = super().form_valid(form)
        messages.success(self.request, 'Account created successfully! Please log in.')
        
        # Log registration event for security monitoring and analytics
        logger.info(f"New user registered: {form.instance.username} as {form.instance.role}")
        
        return response


class UserDashboardView(LoginRequiredMixin, DetailView):
    """
    Personalized user dashboard providing role-based content and functionality.
    
    Implements a comprehensive dashboard system that adapts content based on user
    roles, providing relevant information and quick access to important features.
    Supports viewing both own dashboard and other users' public profiles.
    
    Features:
        - Role-based content (teacher courses vs student enrollments)
        - Recent status updates display
        - Upcoming deadlines for students
        - Course management quick access for teachers
        - Social features (following status, connection management)
        - Profile viewing for other users
    
    Content by Role:
        Teacher:
            - Courses they teach (up to 5 most recent)
            - Course management tools
            - Student enrollment statistics
        
        Student:
            - Enrolled courses (up to 5 most recent)
            - Upcoming assignment deadlines
            - Academic progress indicators
    
    Social Features:
        - User status updates (last 10)
        - Following/follower relationships
        - Public profile viewing
    
    Security:
        - LoginRequiredMixin ensures authentication
        - Profile privacy controls
        - Proper object-level permissions
    """
    
    model = User
    template_name = 'accounts/dashboard.html'
    context_object_name = 'profile_user'
    
    def get_object(self):
        """
        Retrieve the user object for dashboard display.
        
        Returns:
            User: The user whose dashboard should be displayed.
                  Defaults to current authenticated user if no pk provided.
        
        Logic:
            - If pk provided in URL: Display specified user's dashboard
            - If no pk provided: Display current user's dashboard
            - 404 error if specified user doesn't exist
        
        Use Cases:
            - /dashboard/ -> Current user's dashboard
            - /dashboard/user-id/ -> Specific user's public profile
        """
        # Support both personal dashboard and profile viewing
        pk = self.kwargs.get('pk')
        if pk:
            return get_object_or_404(User, pk=pk)
        return self.request.user
    
    def get_context_data(self, **kwargs):
        """
        Build comprehensive context data for dashboard rendering.
        
        Args:
            **kwargs: Additional context data from parent class
        
        Returns:
            dict: Context dictionary containing user-specific dashboard data
        
        Context Data Structure:
            - profile_user: The user whose dashboard is being displayed
            - courses/enrollments: Role-based course information
            - status_updates: Recent user activity (last 10)
            - upcoming_deadlines: Student assignment deadlines (students only)
            - is_following: Social following status (for other users' profiles)
        
        Performance Optimizations:
            - select_related() for course enrollments to reduce DB queries
            - Limited result sets (5 courses, 10 status updates) for fast loading
            - Efficient deadline queries with timezone-aware filtering
        """
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        viewer = self.request.user
        is_own_dashboard = viewer == user
        # Academic detail (enrolments, grades, deadlines) is not public
        can_see_academic_data = is_own_dashboard or viewer.is_teacher
        
        # Role-based course information with query optimization
        if user.is_teacher:
            # Teachers: Show courses they teach with basic stats
            context['courses'] = user.taught_courses.all()[:5]
        elif can_see_academic_data:
            # Students: Show enrolled courses with related course data
            context['enrollments'] = user.enrollments.select_related('course').all()[:5]
        
        # Recent status updates for activity feed - private ones stay with their author
        status_updates = user.status_updates.all()
        if not is_own_dashboard:
            status_updates = status_updates.filter(is_public=True)
        context['status_updates'] = status_updates[:10]
        
        # Student-specific: Upcoming assignment deadlines
        if user.is_student and can_see_academic_data:
            from courses.models import Assignment
            # Query assignments for enrolled courses with future due dates
            context['upcoming_deadlines'] = Assignment.objects.filter(
                course__enrollments__student=user,
                due_date__gte=timezone.now()
            ).order_by('due_date')[:5]
        
        # Social feature: Check following relationship for profile viewing
        if viewer.is_authenticated and not is_own_dashboard:
            context['is_following'] = UserConnection.objects.filter(
                follower=viewer,
                following=user
            ).exists()
        
        return context


@login_required
def dashboard_redirect(request):
    """
    Convenience view to redirect authenticated users to their personal dashboard.
    
    This view serves as the default landing page after login, providing a clean
    URL pattern for user dashboard access without exposing user IDs in the URL.
    
    Args:
        request: HttpRequest object containing authenticated user
    
    Returns:
        HttpResponseRedirect: Redirect to user's personal dashboard
    
    URL Pattern:
        /dashboard/ -> /dashboard/{user.pk}/
    
    Security:
        - @login_required decorator ensures authentication
        - Uses authenticated user's pk for dashboard access
        - Prevents unauthorized dashboard access
    
    Use Cases:
        - Default post-login redirect
        - Navigation link for "My Dashboard"
        - Clean URL for bookmarking personal dashboard
    """
    return redirect('accounts:dashboard', pk=request.user.pk)


class ProfileUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Update user profile"""
    
    model = User
    form_class = UserProfileForm
    template_name = 'accounts/profile_edit.html'
    
    def test_func(self):
        # Users can only edit their own profile
        return self.get_object() == self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, 'Profile updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('accounts:dashboard', kwargs={'pk': self.object.pk})


class StatusUpdateCreateView(LoginRequiredMixin, CreateView):
    """Create a new status update"""
    
    model = StatusUpdate
    form_class = StatusUpdateForm
    template_name = 'accounts/status_form.html'
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        response = super().form_valid(form)
        
        # Create notifications for followers
        from notifications.models import Notification
        followers = self.request.user.followers.all()
        for follower_connection in followers:
            Notification.objects.create(
                recipient=follower_connection.follower,
                notification_type='status',
                title=f'{self.request.user.get_full_name()} posted a status update',
                message=form.instance.content[:100] + '...' if len(form.instance.content) > 100 else form.instance.content,
                link=f'/dashboard/{self.request.user.pk}/'
            )
        
        messages.success(self.request, 'Status posted!')
        return response
    
    def get_success_url(self):
        return reverse_lazy('accounts:dashboard', kwargs={'pk': self.request.user.pk})


class StatusUpdateDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete a status update"""
    
    model = StatusUpdate
    template_name = 'accounts/status_confirm_delete.html'
    
    def test_func(self):
        return self.get_object().user == self.request.user
    
    def get_success_url(self):
        return reverse_lazy('accounts:dashboard', kwargs={'pk': self.request.user.pk})


class UserSearchView(LoginRequiredMixin, ListView):
    """Search for users (teachers only)"""
    
    model = User
    template_name = 'accounts/user_search.html'
    context_object_name = 'users'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = User.objects.exclude(pk=self.request.user.pk)
        
        # Only teachers can search
        if not self.request.user.is_teacher:
            return User.objects.none()
        
        form = UserSearchForm(self.request.GET)
        if form.is_valid():
            query = form.cleaned_data.get('query')
            role = form.cleaned_data.get('role')
            
            if query:
                queryset = queryset.filter(
                    Q(username__icontains=query) |
                    Q(first_name__icontains=query) |
                    Q(last_name__icontains=query) |
                    Q(email__icontains=query)
                )
            
            if role:
                queryset = queryset.filter(role=role)
        
        return queryset.order_by('username')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = UserSearchForm(self.request.GET)
        return context


@require_POST
@login_required
def follow_user(request, pk):
    """Follow/unfollow a user"""
    
    user_to_follow = get_object_or_404(User, pk=pk)
    
    if request.user == user_to_follow:
        messages.error(request, "You cannot follow yourself.")
        return redirect('accounts:dashboard', pk=pk)
    
    connection, created = UserConnection.objects.get_or_create(
        follower=request.user,
        following=user_to_follow
    )
    
    if not created:
        connection.delete()
        messages.success(request, f"You unfollowed {user_to_follow.display_name}")
    else:
        messages.success(request, f"You are now following {user_to_follow.display_name}")
    
    return redirect('accounts:dashboard', pk=pk)