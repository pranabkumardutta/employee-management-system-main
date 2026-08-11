from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.utils import timezone
from .models import Attendance 

@receiver(user_logged_in)
def auto_punch_in(sender, request, user, **kwargs):
    if hasattr(user, 'role') and user.role in ['employee', 'manager', 'hr']:
        today = timezone.localdate()
        
        
        now = timezone.now() 

        Attendance.objects.get_or_create(
            user=user,
            date=today,
            defaults={'login_time': now}
        )

@receiver(user_logged_out)
def auto_punch_out(sender, request, user, **kwargs):
    if user and hasattr(user, 'role') and user.role in ['employee', 'manager' , 'hr']:
        today = timezone.localdate()
        attendance = Attendance.objects.filter(user=user, date=today).first()
        
        if attendance and not attendance.logout_time:
            attendance.logout_time = timezone.now() 
            attendance.save()