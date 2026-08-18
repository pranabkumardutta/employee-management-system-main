from django.db import models
from django.conf import settings

class Query(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    )

    CATEGORY_CHOICES = (
        ('PAYROLL', 'Payroll & Salary'),
        ('LEAVE', 'Leave & Attendance'),
        ('IT', 'IT & Portal Issues'),
        ('GENERAL', 'General HR'),
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='GENERAL')

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='queries'
    )

    message = models.TextField()
    response = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')

    def __str__(self):
        return f"Query from {self.user.email} - {self.status}"