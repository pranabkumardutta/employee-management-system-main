from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.contrib.auth.base_user import BaseUserManager

class User(AbstractUser):
    ROLE_CHOICES = (
    ('employee', 'Employee'),
    ('manager', 'Manager'),
    ('hr', 'HR'),
    ('admin', 'Admin'),
        )

    role = models.CharField(
    max_length=20,
    choices=ROLE_CHOICES,
    default='employee'
    )

    email = models.EmailField(unique=True)

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    USERNAME_FIELD = 'email'

    REQUIRED_FIELDS = [
        'username',
        'first_name',
        'last_name',
        'role'
    ]
    def __str__(self):
        return f"{self.get_full_name()} - {self.role}"
    
class Employee(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    )

    # 1-to-1 link to the Authentication model
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employee_profile') 
    
    # Core fields from the Requirement Document
    employee_id = models.CharField(max_length=50, unique=True) 
    phone_number = models.CharField(max_length=15) 
    department = models.CharField(max_length=100) 
    designation = models.CharField(max_length=100)
    
    # Self-referential relationship for the Reporting Manager
    reporting_manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='team_members')
    date_of_birth = models.DateField(null=True, blank=True)
    date_of_joining = models.DateField()
    # salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    profile_picture = models.ImageField
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')

    @property
    def is_active(self):
        return self.status == 'active'

    @property
    def join_date(self):
        return self.date_of_joining

    def __str__(self):
        return f"{self.employee_id} - {self.user.get_full_name()}"

class PasswordResetRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('sent', 'Link Sent'),
        ('completed', 'Password Reset'),
        ('expired', 'Link Expired'),
    )
    
    # Link this to User instead of Employee, as managers may also reset passwords
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_requests')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    token = models.CharField(max_length=255, blank=True, null=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['token']),
        ]
    
    def __str__(self):
        return f"Reset request for {self.user.email} - {self.status}"
    
    def is_token_valid(self):
        """
        Check if reset token is still valid (not expired)
        Returns: bool
        """
        if not self.expires_at:
            return False
        return timezone.now() < self.expires_at
    
    def mark_as_sent(self):
        """Mark request as sent with current timestamp"""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save()
    
    def mark_as_completed(self):
        """Mark request as completed after successful password reset"""
        self.status = 'completed'
        self.save()
    
    def mark_as_expired(self):
        """Mark request as expired"""
        self.status = 'expired'
        self.save()

class Document(models.Model):
    """Master list of document types - HR can add/remove document requirements"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class HrRequestDocument(models.Model):
    """HR request for specific document from user"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hr_document_request')
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    # Link to employee's submission (initially null, filled when employee uploads)
    employee_document = models.OneToOneField(
        'EmployeeDocument',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='request'
    )
    
    requested_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(max_length=200, blank=True, null=True)
    
    class Meta:
        # unique_together = ('user', 'document')
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.document.name} ({self.status})"


class EmployeeDocument(models.Model):
    """Employee's uploaded document"""
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='employee_documents')
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='submissions')
    documents = models.FileField(upload_to='documents/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    remarks = models.TextField(max_length=200, blank=True, null=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.document.name}"
    

#---------NOTIFICATION---------#
class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('BIRTHDAY', 'Birthday'),
        ('ANNIVERSARY', 'Work Anniversary'),
    )

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    desc= models.TextField()

    class Meta:
        ordering = ['-created_at'] # Ensures the newest notifications appear at the top

    def __str__(self):
        return f"{self.notification_type} for {self.recipient.username}"
    
#---------JOB POSTING-----------#
# models.py

import uuid # <-- For secure email links

class JobPosting(models.Model):
    is_active = models.BooleanField(default=True, help_text="Turn off to hide from candidates.")
    title = models.CharField(max_length=50)
    desc = models.TextField()
    exp = models.IntegerField()
    role = models.CharField(max_length=50)
    sal = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_date = models.DateTimeField()

    def __str__(self):
        return f"{self.title} - {self.created_at.strftime('%Y-%m-%d')}"
    
class JobApplicants(models.Model):
    STATUS_CHOICES = (
        ('Pending_Resume', 'Waiting for Candidate Resume'), # <-- NEW
        ('Pending', 'Pending Review'),
        ('Reviewed', 'Under Review'),
        ('Interview', 'Interview Scheduled'),
        ('Rejected', 'Rejected'),
        ('Hired', 'Hired'),
    )

    job_title = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name='job_applications')
    name = models.CharField(max_length=50)
    email = models.EmailField(max_length=100)
    # Made optional because the referrer won't have this info
    phone = models.CharField(max_length=15, null=True, blank=True) 
    resume = models.FileField(upload_to='resume/', null=True, blank=True) 
    
    refer = models.ForeignKey(Employee, on_delete=models.CASCADE, null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    
    # Secure token for email links
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True) 
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} applied for {self.job_title.title}"

class Interview(models.Model):
    STATUS_CHOICES = (
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )

    applicant = models.ForeignKey(JobApplicants, on_delete=models.CASCADE, related_name='interviews')
    # The employee who will conduct the interview (can be HR or a Manager)
    interviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='conducted_interviews')
    
    scheduled_at = models.DateTimeField()
    location_or_link = models.CharField(max_length=255, help_text="Zoom link, Google Meet, or Office Room No.")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Scheduled')
    notes = models.TextField(null=True, blank=True, help_text="Any instructions for the interviewer or candidate.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Interview: {self.applicant.name} with {self.interviewer.get_full_name()}"

class UserManager(BaseUserManager):

    def create_user(
        self,
        username,
        email,
        password=None,
        **extra_fields
    ):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)

        user = self.model(
            username=username,
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        username,
        email,
        password=None,
        **extra_fields
    ):

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        # Superuser doesn't need HR/employee/manager role
        extra_fields['role'] = 'admin'

        return self.create_user(
            username=username,
            email=email,
            password=password,
            **extra_fields
        )


 
from django.conf import settings


class ApprovalRequest(models.Model):

    ACTION_CHOICES = [
        ("CREATE", "Create"),
        ("UPDATE", "Update"),
        ("DELETE", "Delete"),
    ]

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="approval_requests"
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    model_name = models.CharField(max_length=100)

    object_id = models.IntegerField(
        null=True,
        blank=True
    )

    data = models.JSONField(
        default=dict
    )

    reason = models.TextField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_approvals"
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.action} - {self.model_name} - {self.status}"