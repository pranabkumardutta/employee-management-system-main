from django.urls import path
from . import views

urlpatterns = [
    # Employee Attendance
    path('punch-in/', views.punch_in, name='punch-in'),
    path('punch-out/', views.punch_out, name='punch-out'),
    path('records/', views.attendance_records, name='attendance-records'),
    path('team/attendance/', views.view_team_attendance, name='view-team-attendance'),
    path('team/attendance/details/<int:employee_id>/', views.employee_attendance_detail, name='employee-attendance-detail'),
    path('employee/attendance/', views.view_team_attendance, name='employee-attendance'),
    
]