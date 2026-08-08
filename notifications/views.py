"""
Views for notifications
"""

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from .models import Notification


def _safe_redirect_target(request, url):
    """Return url only if it points back at this site, otherwise None"""
    if url and url_has_allowed_host_and_scheme(
        url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return url
    return None


class NotificationListView(LoginRequiredMixin, ListView):
    """List user notifications"""
    
    model = Notification
    template_name = 'notifications/list.html'
    context_object_name = 'notifications'
    paginate_by = 20
    
    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unread_count'] = self.get_queryset().filter(is_read=False).count()
        return context


@require_POST
@login_required
def mark_as_read(request, pk):
    """Mark notification as read"""
    
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.is_read = True
    notification.save()
    
    target = (
        _safe_redirect_target(request, request.POST.get('next'))
        or _safe_redirect_target(request, notification.link)
    )
    if target:
        return redirect(target)
    
    return redirect('notifications:list')


@require_POST
@login_required
def mark_all_as_read(request):
    """Mark all notifications as read"""
    
    Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True)
    
    return redirect('notifications:list')


@require_POST
@login_required
def delete_notification(request, pk):
    """Delete a single notification"""
    
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.delete()
    
    # Return to notifications list or previous page
    target = _safe_redirect_target(request, request.POST.get('next'))
    return redirect(target or 'notifications:list')


@require_POST
@login_required
def delete_all_notifications(request):
    """Delete all notifications for user"""
    
    Notification.objects.filter(recipient=request.user).delete()
    
    return redirect('notifications:list')