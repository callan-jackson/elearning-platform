"""
URL routing for courses app
"""

from django.urls import path

from . import views

app_name = 'courses'

urlpatterns = [
    # Course browsing
    path('', views.CourseListView.as_view(), name='list'),
    path('<slug:slug>/', views.CourseDetailView.as_view(), name='detail'),
    
    # Course management (teachers)
    path('create/new/', views.CourseCreateView.as_view(), name='create'),
    path('<slug:slug>/edit/', views.CourseUpdateView.as_view(), name='edit'),
    path('<slug:slug>/delete/', views.CourseDeleteView.as_view(), name='delete'),
    path('<slug:slug>/material/upload/', views.upload_material, name='upload_material'),
    path('<slug:slug>/student/<uuid:student_id>/block/', views.block_student, name='block_student'),
    path('<slug:slug>/assignment/new/', views.AssignmentCreateView.as_view(), name='assignment_create'),
    path('assignment/<int:pk>/edit/', views.AssignmentUpdateView.as_view(), name='assignment_edit'),
    path('assignment/<int:pk>/delete/', views.AssignmentDeleteView.as_view(), name='assignment_delete'),
    path('material/<int:pk>/download/', views.download_material, name='material_download'),
    path('material/<int:pk>/edit/', views.CourseMaterialUpdateView.as_view(), name='material_edit'),
    path('material/<int:pk>/delete/', views.CourseMaterialDeleteView.as_view(), name='material_delete'),
    
    # Student actions
    path('<slug:slug>/enroll/', views.enroll_course, name='enroll'),
    path('<slug:slug>/unenroll/', views.unenroll_course, name='unenroll'),
    path('<slug:slug>/feedback/', views.CourseFeedbackCreateView.as_view(), name='feedback'),
    path('<slug:slug>/feedback/edit/', views.CourseFeedbackEditView.as_view(), name='feedback_edit'),
]