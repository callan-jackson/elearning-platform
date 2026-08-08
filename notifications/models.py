"""
Notification models
"""

from django.db import models

from accounts.models import User


class Notification(models.Model):
    """User notifications"""
    
    NOTIFICATION_TYPES = [
        ('enrollment', 'New Enrollment'),
        ('material', 'New Material'),
        ('assignment', 'New Assignment'),
        ('message', 'New Message'),
        ('feedback', 'New Feedback'),
        ('status', 'Status Update'),
    ]
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Optional links
    link = models.URLField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.recipient.username} - {self.title}"