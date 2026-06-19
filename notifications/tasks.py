"""
Celery tasks for asynchronous notifications
Implements task queue patterns from lectures
"""

from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_enrollment_notification(enrollment_id):
    """Send notification when student enrolls in course"""
    
    from courses.models import Enrollment
    from .models import Notification
    
    try:
        enrollment = Enrollment.objects.select_related('student', 'course', 'course__teacher').get(id=enrollment_id)
        
        # Create notification for teacher
        notification = Notification.objects.create(
            recipient=enrollment.course.teacher,
            notification_type='enrollment',
            title='New Student Enrolled',
            message=f'{enrollment.student.display_name} has enrolled in {enrollment.course.title}',
            link=reverse('courses:detail', kwargs={'slug': enrollment.course.slug})
        )
        
        # Send email notification
        if enrollment.course.teacher.email:
            subject = f'New enrollment in {enrollment.course.code}'
            message = render_to_string('notifications/email/enrollment.txt', {
                'enrollment': enrollment
            })
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [enrollment.course.teacher.email],
                fail_silently=False,
            )
        
        logger.info(f"Enrollment notification sent for {enrollment.id}")
        
    except Enrollment.DoesNotExist:
        logger.error(f"Enrollment {enrollment_id} not found")
    except Exception as e:
        logger.error(f"Error sending enrollment notification: {str(e)}")


@shared_task
def send_material_notification(material_id):
    """Send notification when new material is uploaded"""
    
    from courses.models import CourseMaterial
    from .models import Notification
    
    try:
        material = CourseMaterial.objects.select_related('course').get(id=material_id)
        
        # Get all enrolled students
        enrollments = material.course.enrollments.filter(
            is_active=True,
            is_blocked=False
        ).select_related('student')
        
        # Create notifications for all students
        notifications = []
        for enrollment in enrollments:
            notifications.append(Notification(
                recipient=enrollment.student,
                notification_type='material',
                title='New Course Material',
                message=f'New material "{material.title}" uploaded to {material.course.title}',
                link=reverse('courses:detail', kwargs={'slug': material.course.slug})
            ))
        
        Notification.objects.bulk_create(notifications)
        
        # Send email notifications (in batches to avoid overwhelming email server)
        student_emails = [e.student.email for e in enrollments if e.student.email]
        
        if student_emails:
            subject = f'New material in {material.course.code}'
            message = render_to_string('notifications/email/material.txt', {
                'material': material
            })
            
            # Send in batches of 50
            for i in range(0, len(student_emails), 50):
                batch = student_emails[i:i+50]
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    batch,
                    fail_silently=False,
                )
        
        logger.info(f"Material notifications sent for {material.id}")
        
    except CourseMaterial.DoesNotExist:
        logger.error(f"Material {material_id} not found")
    except Exception as e:
        logger.error(f"Error sending material notification: {str(e)}")


@shared_task
def cleanup_old_notifications():
    """Periodic task to clean up old read notifications"""
    
    from datetime import timedelta
    from django.utils import timezone
    from .models import Notification
    
    # Delete read notifications older than 30 days
    cutoff_date = timezone.now() - timedelta(days=30)
    deleted_count = Notification.objects.filter(
        is_read=True,
        created_at__lt=cutoff_date
    ).delete()[0]
    
    logger.info(f"Deleted {deleted_count} old notifications")