# attendance/models.py
from django.db import models
from django.conf import settings 

class Attendance(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='attendance_records'
    )
    
    login_time = models.DateTimeField(null=True, blank=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    date = models.DateField(auto_now_add=True)

    @property
    def total_working_hours(self):
        """Calculate total working hours for the day"""
        if self.login_time and self.logout_time:
            delta = self.logout_time - self.login_time
            hours = delta.total_seconds() / 3600
            return round(hours, 2)
        return None

    class Meta:
        unique_together = ('user', 'date')