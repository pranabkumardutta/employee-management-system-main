"""
Context processors for Employee Management System
Makes data available to all templates
"""

from .models import PasswordResetRequest


def password_reset_notifications(request):
    """
    Add pending password reset request count to context for HR/Admin users
    This makes it available to all templates that use this context processor
    """
    context = {
        'pending_reset_count': 0,
    }
    
    # Only add pending count if user is authenticated and is HR
    if request.user.is_authenticated and request.user.role == 'hr':
        pending_count = PasswordResetRequest.objects.filter(status='pending').count()
        context['pending_reset_count'] = pending_count
    
    return context