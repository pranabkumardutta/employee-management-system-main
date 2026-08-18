from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .models import Query


@login_required(login_url='login')
def submit_query(request):
    """Submit a query or feedback"""
    if request.method == 'POST':
        message = request.POST.get('message', '').strip()
        
        if not message:
            messages.error(request, 'Message cannot be empty')
            return render(request, 'feedback/submit_query.html')
        
        if len(message) < 10:
            messages.error(request, 'Message must be at least 10 characters long')
            return render(request, 'feedback/submit_query.html')
        
        # Create the query
        Query.objects.create(
            user=request.user,
            message=message
        )
        
        messages.success(request, 'Query submitted successfully! We will respond soon.')
        return redirect('query-status')
    
    return render(request, 'feedback/submit_query.html')


@login_required(login_url='login')
def query_status(request):
    """View all submitted queries and their status"""
    queries = Query.objects.filter(user=request.user).order_by('-id')
    
    # Calculate status counts
    open_count = queries.filter(status='open').count()
    in_progress_count = queries.filter(status='in_progress').count()
    resolved_count = queries.filter(status='resolved').count()
    
    context = {
        'queries': queries,
        'open_count': open_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
    }
    return render(request, 'feedback/query_status.html', context)


@login_required(login_url='login')
def view_team_queries(request):
    """Reporting Manager: View and respond to team member queries"""
    if request.user.role != 'manager' and request.user.role != 'hr':
        messages.error(request, 'Access denied. Only reporting managers and HR personnel can view this page.')
        return redirect('employee-dashboard')
    
    try:
        from accounts.models import Employee
        manager_employee = Employee.objects.get(user=request.user)
        team_members = Employee.objects.filter(reporting_manager=manager_employee)
        team_user_ids = [emp.user.id for emp in team_members]
        
        # Get queries from team members
        queries = Query.objects.filter(
            user__id__in=team_user_ids
        ).select_related('user').order_by('-id')

        resolved_queries = Query.objects.filter(
            user__id__in=team_user_ids,
            status='resolved'
            ).select_related('user').order_by('-id')
        
        in_progress_queries = Query.objects.filter(
            user__id__in=team_user_ids,
            status='in_progress' 
            ).select_related('user').order_by('-id')
        
        open_queries = Query.objects.filter(
            user__id__in=team_user_ids,
            status='open' 
            ).select_related('user').order_by('-id')
        
        # Calculate status counts
        open_count = open_queries.count()
        in_progress_count = in_progress_queries.count()
        resolved_count = resolved_queries.count()
        
        context = {
            'queries': queries,
            'open_count': open_count,
            'in_progress_count': in_progress_count,
            'resolved_count': resolved_count,
            'team_members': team_members,
            'open_queries': open_queries,
            'resolved_queries': resolved_queries,
            'in_progress_queries': in_progress_queries,
        }
        return render(request, 'feedback/team_queries.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found')
        return redirect('employee-dashboard')


@login_required(login_url='login')
def respond_to_query(request, query_id):
    """Reporting Manager: Respond to a specific query"""
    if request.user.role != 'manager' and request.user.role != 'hr':
        messages.error(request, 'Access denied. Only reporting managers and HR personnel can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        query = Query.objects.get(id=query_id)
        
        # Check if the query belongs to manager's team
        from accounts.models import Employee
        manager_employee = Employee.objects.get(user=request.user)
        if query.user.employee_profile.reporting_manager != manager_employee and request.user.role != 'hr':
            messages.error(request, 'You can only respond to queries from your team members.')
            return redirect('view-team-queries')
        
        if request.method == 'POST':
            response = request.POST.get('response', '').strip()
            
            # Check if the HTML checkbox was checked
            is_resolved = request.POST.get('mark_resolved') == 'on'
            
            if response:
                query.response = response
                
                # Update status based on the checkbox
                if is_resolved:
                    query.status = 'resolved'
                else:
                    query.status = 'in_progress'
                    
                query.save()
                messages.success(request, 'Response submitted successfully.')
                return redirect('view-team-queries')
            else:
                messages.error(request, 'Please provide a response.')
        
        context = {
            'query': query,
        }
        return render(request, 'feedback/respond_query.html', context)
        
    except Query.DoesNotExist:
        messages.error(request, 'Query not found.')
        return redirect('view-team-queries')
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found.')
        return redirect('employee-dashboard')

@login_required(login_url='login')
def manage_queries(request):
    """HR/Admin: Manage all queries/feedback"""
    if request.user.role != 'hr' and request.user.role != 'manager':
        messages.error(request, 'Access denied. Only HRs and Managers can view this page.')
        return redirect('employee-dashboard')
    
    from feedback.models import Query
    
    queries = Query.objects.select_related('user').all().order_by('-id')
    
    # Calculate status counts
    open_count = queries.filter(status='open').count()
    in_progress_count = queries.filter(status='in_progress').count()
    resolved_count = queries.filter(status='resolved').count()
    
    context = {
        'queries': queries,
        'open_count': open_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
    }
    return render(request, 'feedback/manage_queries.html', context)


@login_required(login_url='login')
def hr_respond_query(request, query_id):
    """HR/Admin: Respond to any query"""
    if request.user.role != 'hr':
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    from feedback.models import Query
    
    try:
        query = Query.objects.get(id=query_id)
        
        if request.method == 'POST':
            response = request.POST.get('response', '').strip()
            status = request.POST.get('status', 'in_progress')
            
            if response:
                query.response = response
                query.status = status
                query.save()
                messages.success(request, 'Response submitted successfully.')
                return redirect('manage-queries')
            else:
                messages.error(request, 'Please provide a response.')
        
        context = {
            'query': query,
        }
        return render(request, 'feedback/hr_respond_query.html', context)
        
    except Query.DoesNotExist:
        messages.error(request, 'Query not found.')
        return redirect('manage-queries')