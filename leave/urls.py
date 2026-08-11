from django.urls import path
from . import views

urlpatterns = [
    # Employee Leave Management
    path('apply/', views.apply_leave, name='apply-leave'),
    path('status/', views.leave_status, name='leave-status'),
    
    # Manager Leave Management
    path('team/', views.view_team_leaves, name='view-team-leaves'),
    path('<int:leave_id>/approve/', views.approve_leave, {'action': 'approve'}, name='approve-leave'),
    path('<int:leave_id>/reject/', views.approve_leave, {'action': 'reject'}, name='reject-leave'),
    path('<int:leave_id>/review/', views.approve_leave, name='review-leave'),
]