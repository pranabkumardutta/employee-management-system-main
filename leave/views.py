from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone

from accounts.models import Employee
from .models import Leave


@login_required(login_url='login')
def apply_leave(request):
    """Allow employees to apply for leave"""
    context = {
        'leave_type': Leave._meta.get_field('leave_type').choices
    }
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        reason = request.POST.get('reason')
        leave_type = request.POST.get('leave_type')
        
        # Validation
        if not start_date or not end_date or not reason or not leave_type:
            messages.error(request, 'All fields are required')
            return render(request, 'leave/apply_leave.html')
        
        # Ensure start_date is not in the past
        if timezone.datetime.strptime(start_date, '%Y-%m-%d').date() < timezone.localdate():
            messages.error(request, 'Start date cannot be in the past')
            return render(request, 'leave/apply_leave.html', context)
        
        # Ensure end_date is not before start_date
        if end_date < start_date:
            messages.error(request, 'End date must be after start date')
            return render(request, 'leave/apply_leave.html', context)
        
        # Create leave request
        Leave.objects.create(
            user=request.user,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
            leave_type=leave_type
        )
        
        messages.success(request, 'Leave request submitted successfully!')
        return redirect('leave-status')
    
    return render(request, 'leave/apply_leave.html', context)


@login_required(login_url='login')
def leave_status(request):
    """View all leave requests and their status"""
    leave_requests = Leave.objects.filter(user=request.user).order_by('-id')
    
    # Calculate summary statistics
    pending_count = leave_requests.filter(status='pending').count()
    approved_count = leave_requests.filter(status='approved').count()
    rejected_count = leave_requests.filter(status='rejected').count()
    
    context = {
        'leave_requests': leave_requests,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    }
    return render(request, 'leave/leave_status.html', context)


@login_required(login_url='login')
def view_team_leaves(request):
    """Reporting Manager: View leave requests from team members"""
    try:
        manager_employee = Employee.objects.get(user=request.user)
        # Check if user is a reporting manager
        if request.user.role != 'manager':
            messages.error(request, 'Access denied. Only reporting managers can view this page.')
            return redirect('employee-dashboard')
        
        # Get all team members' leave requests
        team_members = Employee.objects.filter(reporting_manager=manager_employee)
        team_user_ids = [emp.user.id for emp in team_members]
        
        leave_requests = Leave.objects.filter(
            user__id__in=team_user_ids
        ).select_related('user__employee_profile').order_by('-id')
        
        # Calculate summary statistics
        pending_count = leave_requests.filter(status='pending').count()
        approved_count = leave_requests.filter(status='approved').count()
        rejected_count = leave_requests.filter(status='rejected').count()
        
        context = {
            'leave_requests': leave_requests,
            'pending_count': pending_count,
            'approved_count': approved_count,
            'rejected_count': rejected_count,
            'team_members': team_members,
        }
        return render(request, 'leave/team_leaves.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found')
        return redirect('employee-dashboard')


@login_required(login_url='login')
def approve_leave(request, leave_id, action=None):
    """Reporting Manager: Approve or reject leave requests"""
    if request.user.role != 'manager':
        messages.error(request, 'Access denied. Only reporting managers can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        leave_request = Leave.objects.get(id=leave_id)
        
        # Check if the leave request belongs to manager's team
        manager_employee = Employee.objects.get(user=request.user)
        if leave_request.user.employee_profile.reporting_manager != manager_employee:
            messages.error(request, 'You can only manage leave requests for your team members.')
            return redirect('view-team-leaves')
        
        if request.method == 'POST':
            action = request.POST.get('action')
            if action == 'approve':
                leave_request.status = 'approved'
                leave_request.approved_by = request.user
                messages.success(request, f'Leave request for {leave_request.user.get_full_name()} has been approved.')
            elif action == 'reject':
                leave_request.status = 'rejected'
                leave_request.approved_by = request.user
                messages.success(request, f'Leave request for {leave_request.user.get_full_name()} has been rejected.')
            
            leave_request.save()
            return redirect('view-team-leaves')
        
        context = {
            'leave_request': leave_request,
        }
        return render(request, 'leave/approve_leave.html', context)
        
    except Leave.DoesNotExist:
        messages.error(request, 'Leave request not found.')
        return redirect('view-team-leaves')
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found.')
        return redirect('employee-dashboard')


    