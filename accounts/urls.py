"""
URL routing for accounts app
"""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('', views.dashboard_redirect, name='home'),
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Profile management
    path('dashboard/', views.dashboard_redirect, name='dashboard_redirect'),
    path('dashboard/<uuid:pk>/', views.UserDashboardView.as_view(), name='dashboard'),
    path('profile/<uuid:pk>/edit/', views.ProfileUpdateView.as_view(), name='profile_edit'),
    
    # Status updates
    path('status/new/', views.StatusUpdateCreateView.as_view(), name='status_create'),
    path('status/<int:pk>/delete/', views.StatusUpdateDeleteView.as_view(), name='status_delete'),
    
    # User interactions
    path('users/search/', views.UserSearchView.as_view(), name='user_search'),
    path('users/<uuid:pk>/follow/', views.follow_user, name='follow_user'),
]