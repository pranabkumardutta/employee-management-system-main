from django import forms
from .models import *


class DocumentRequest(forms.Form):
    """Form for HR to request multiple documents from a user"""
    user = forms.ModelChoiceField(
        queryset=User.objects.exclude(role='hr'),
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_user'
        }),
        label="Select User",
        help_text="Select an employee or manager to request documents from"
    )
    
    documents = forms.ModelMultipleChoiceField(
        queryset=Document.objects.filter(status='active'),
        widget=forms.CheckboxSelectMultiple,
        label="Select Document Types to Request",
        help_text="Check all document types you need from the selected user"
    )



class DocumentManagementForm(forms.ModelForm):
    """Form for HR to add/edit document types"""
    class Meta:
        model = Document
        fields = ['name', 'status']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter document name (e.g., Passport, PAN Card)',
                'id': 'id_name'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_status'
            }),
        }
        labels = {
            'name': 'Document Type Name',
            'status': 'Status'
        }
        help_texts = {
            'name': 'E.g., Passport, PAN Card, Aadhar Card, etc.',
            'status': 'Active documents will appear in the request form'
        }

class DocumentUploadForm(forms.ModelForm):
    """Form for employees to upload requested documents"""
    class Meta:
        model = EmployeeDocument
        fields = ['documents', 'remarks']
        widgets = {
            'documents': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png',
                'id': 'id_documents'
            }),
            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add any remarks about this document (optional)'
            }),
        }
        labels = {
            'documents': 'Upload Document File',
            'remarks': 'Remarks (Optional)'
        }


class DocumentApprovalForm(forms.ModelForm):
    """Form for HR to approve or reject documents"""
    DECISION_CHOICES = [
        ('approved', 'Approve'),
        ('rejected', 'Reject'),
    ]
    
    decision = forms.ChoiceField(
        choices=DECISION_CHOICES,
        widget=forms.RadioSelect,
        label="Decision"
    )
    
    class Meta:
        model = HrRequestDocument
        fields = ['remarks']
        widgets = {
            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Add remarks or reason for rejection (optional)'
            }),
        }
        labels = {
            'remarks': 'Remarks (Optional)'
        }

#-----------JOB POSTING-------------#
# forms.py
from django import forms
from .models import JobPosting, JobApplicants

class JobPostingForm(forms.ModelForm):
    class Meta:
        model = JobPosting
        fields = ["title", "desc", "exp", "role", "sal", "last_date"]
        widgets = {
            'last_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }


# 2. Form for an Employee referring someone else
class ReferralForm(forms.ModelForm):
    class Meta:
        model = JobApplicants
        fields = ["name", "email", "remarks"] 
        widgets = {
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Why are they a good fit?'})
        }

# 3. Form for the Candidate completing their emailed link
class CandidateCompletionForm(forms.ModelForm):
    class Meta:
        model = JobApplicants
        fields = ["phone", "resume"]
        widgets = {'resume': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx'})}



class ScheduleInterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = ['interviewer', 'scheduled_at', 'location_or_link', 'notes']
        widgets = {
            # This 'datetime-local' type gives you a native calendar + clock UI!
            'scheduled_at': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'interviewer': forms.Select(attrs={'class': 'form-select'}),
            'location_or_link': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://zoom.us/j/123...'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }