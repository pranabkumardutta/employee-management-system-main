"""
Email utility functions for forgot password and notifications
"""

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings


def send_password_reset_email(user_email, reset_link, user_name):
    """
    Send password reset email to user
    
    Args:
        user_email: Employee/Manager email address
        reset_link: Complete reset link URL
        user_name: Employee/Manager full name
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        subject = "Password Reset Request - Employee Management System"
        
        # Prepare email context
        context = {
            'user_name': user_name,
            'reset_link': reset_link,
            'expiration_hours': 24,
        }
        
        # Render HTML email
        html_message = render_to_string('emails/password_reset.html', context)
        
        # Render plain text email
        text_message = render_to_string('emails/password_reset.txt', context)
        
        # Create and send email
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user_email],
        )

        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
        
        return True
    
    except Exception as e:
        print(f"Error sending password reset email to {user_email}: {str(e)}")
        return False


def send_reset_request_notification(hr_emails):
    """
    Send notification to HR about password reset requests (optional - for admin emails)
    Currently not used, but available for future notifications to HR via email
    
    Args:
        hr_emails: List of HR email addresses
    
    Returns:
        bool: True if email sent successfully
    """
    try:
        subject = "New Password Reset Request - Employee Management System"
        message = "An employee or manager has requested a password reset. Please visit the HR dashboard to review and send reset links."
        
        email = EmailMultiAlternatives(
            subject=subject,
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=hr_emails,
        )
        email.send(fail_silently=False)
        
        return True
    
    except Exception as e:
        print(f"Error sending HR notification: {str(e)}")
        return False
