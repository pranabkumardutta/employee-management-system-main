from django.urls import path
from . import views

urlpatterns = [
    # admin
    path('admin-login/',views.admin_login,name='admin-login'),
    path('admin-dashboard/',views.admin_dashboard,name='admin-dashboard'),
    path('admin-approvals/', views.admin_approvals, name='admin-approvals'),
   path('admin-approvals/<int:approval_id>/approve/',views.approve_employee_request,name='approve-employee-request'),
    path('admin-approvals/<int:approval_id>/reject/',views.reject_employee_request,name='reject-employee-request'),

    # Authentication
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboards
    path('dashboard/', views.employee_dashboard, name='employee-dashboard'),
    path('manager/dashboard/', views.manager_dashboard, name='manager-dashboard'),
    path('hr/dashboard/', views.hr_dashboard, name='hr-dashboard'),
    
    # Profile Management
    path('profile/', views.view_profile, name='view-profile'),
    
    # Team Management (Manager)
    path('team/members/', views.view_team_members, name='view-team-members'),
    
    # Employee Management (HR)
    path('hr/employees/', views.manage_employees, name='manage-employees'),
    path('hr/employees/add/', views.add_employee, name='add-employee'),
    path('hr/employees/<int:employee_id>/view/', views.view_employee, name='view-employee'),
    path('hr/employees/<int:employee_id>/attendance/', views.view_employee_attendance, name='employee-attendance'),
    path('hr/employees/<int:employee_id>/leave-history/', views.view_employee_leave_history, name='employee-leave-history'),
    path('hr/employees/<int:employee_id>/queries/', views.view_employee_queries, name='employee-queries'),
    path('hr/employees/<int:employee_id>/edit/', views.edit_employee, name='edit-employee'),
    path('hr/employees/<int:employee_id>/deactivate/', views.delete_employee, name='deactivate-employee'),
    path('hr/employees/<int:employee_id>/activate/', views.activate_employee, name='activate-employee'),
    path('hr/employees/<int:employee_id>/assign-manager/', views.assign_reporting_manager, name='assign-manager'),
    
    # Reports (HR)
    path('hr/reports/', views.hr_reports, name='hr-reports'),
    
    # Password Reset (Forgot Password)
    path('forgot-password/', views.forgot_password_request, name='forgot-password'),
    path('reset-password/<str:email>/<str:token>/', views.reset_password_confirm, name='reset-password-confirm'),
    path('hr/password-reset-requests/', views.password_reset_requests_list, name='password-reset-requests'),
    path('hr/send-reset-link/<int:request_id>/', views.hr_send_reset_link, name='send-reset-link'),
    
    
    # Document Type Management (HR)
    path('hr/manage-document/',views.manage_document,name='manage-document'),
    path('hr/request-document/',views.hr_document_request,name="request-document"),
    path('hr/document-types/', views.manage_document_types, name='manage-document-types'),
    path('hr/document-types/add/', views.add_document_type, name='add-document-type'),
    path('hr/document-types/<int:doc_id>/edit/', views.edit_document_type, name='edit-document-type'),
    path('hr/document-types/<int:doc_id>/deactivate/', views.deactivate_document_type, name='deactivate-document-type'),
    path('hr/document-types/<int:doc_id>/activate/', views.activate_document_type, name='activate-document-type'),
    path('my-documents/', views.document_hub, name='document-hub'),
    
    # 2. The Specific Upload Link (Requires the specific REQUEST ID)
    path('upload-document/<int:request_id>/', views.upload_requested_document, name='upload-documents'),
    path('review-document/<int:doc_id>/', views.review_document, name='review-document'),

    # job posting URLs
    path('jobs/', views.job_board, name='job-board'),
path('jobs/new/', views.create_job_posting, name='create-job'),
path('jobs/<int:job_id>/refer/', views.refer_candidate, name='refer-candidate'),
path('jobs/complete/<uuid:token>/', views.complete_referral, name='complete-referral'),
path('hr/applicant/tracking', views.applicant_tracking, name='applicant-tracking'),
path('jobs/applicant/<int:applicant_id>/status/<str:new_status>/', views.update_applicant_status, name='update-applicant-status'),
path('jobs/applicant/<int:applicant_id>/schedule-interview/', views.schedule_interview, name='schedule-interview'),
path('hr/interviews/', views.scheduled_interviews, name='scheduled-interviews'),
path('hr/interviews/<int:interview_id>/status/<str:new_status>/', views.update_interview_status, name='update-interview-status'),
path('jobs/<int:job_id>/toggle/', views.toggle_job_status, name='toggle-job-status'),
path('jobs/<int:job_id>/republish/', views.republish_job, name='republish-job'),



]