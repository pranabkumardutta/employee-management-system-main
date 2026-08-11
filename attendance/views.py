from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.core.paginator import Paginator
from accounts.models import *
from .models import *
from datetime import datetime
import datetime as dt
from django.db.models import Q

@login_required
def punch_in(request):
    """Employee punch in for the day"""
    today = timezone.localdate()
    
    # Try to get or create attendance record
    attendance_record, created = Attendance.objects.get_or_create(
        user=request.user,
        date=today,
        defaults={'login_time': timezone.now()}
    )
    
    if not created:
        # Record already exists
        if attendance_record.login_time:
            messages.warning(request, "You have already punched in today!")
        else:
            # Record exists but no login_time, set it
            attendance_record.login_time = timezone.now()
            attendance_record.save()
            messages.success(request, "Punched in successfully. Have a great shift!")
    else:
        messages.success(request, "Punched in successfully. Have a great shift!")
    
    return redirect('employee-dashboard')


@login_required
def punch_out(request):
    """Employee punch out for the day"""
    today = timezone.now()
    
    existing_record = Attendance.objects.filter(user=request.user, date=today).first()
    
    if not existing_record:
        messages.error(request, "You need to punch in first!")
        return redirect('employee-dashboard')
        
    if existing_record.logout_time:
        messages.warning(request, "You have already punched out today.")
        return redirect('employee-dashboard')
    
    existing_record.logout_time = timezone.now()
    existing_record.save()
    
    # Calculate working hours
    working_hours = (existing_record.logout_time - existing_record.login_time).total_seconds() / 3600
    
    messages.success(request, f"Punched out successfully. Working hours: {working_hours:.2f} hours")
    return redirect('employee-dashboard')


from django.utils import timezone  # Make sure this is imported at the top!

@login_required(login_url='login')
def attendance_records(request):
    """View all attendance records for the logged-in employee"""
    
    # 1. Get the history
    attendance_records = Attendance.objects.filter(user=request.user).order_by('-date')
    
    # 2. Calculate Summary Stats for the KPI cards
    complete_days_count = attendance_records.filter(login_time__isnull=False, logout_time__isnull=False).count()
    total_days = attendance_records.count()
    attendance_percentage = int((complete_days_count / total_days) * 100) if total_days > 0 else 0
    
    avg_hours_per_day = 0
    if complete_days_count > 0:
        avg_hours_per_day = round(
            sum([record.total_working_hours or 0 for record in attendance_records]) / complete_days_count,
            2
        )

    # 3. Grab today's specific record for the punch buttons and Today's Activity card
    today = timezone.localdate()
    attendance_today = Attendance.objects.filter(user=request.user, date=today).first()

    context = {
        'attendance_records': attendance_records,
        
        # Required for the Punch In/Out button and Today's Activity Card
        'attendance_today': attendance_today,
        'has_punched_in': bool(attendance_today and attendance_today.login_time),
        'has_punched_out': bool(attendance_today and attendance_today.logout_time),
        
        # Required for the top Summary KPI Cards
        'complete_days_count': complete_days_count,
        'attendance_percentage': attendance_percentage,
        'avg_hours_per_day': avg_hours_per_day,
        
        # Tells the template we are looking at our own records, not someone else's
        'viewing_employee': False, 
    }
    return render(request, 'attendance/records.html', context)


@login_required(login_url='login')
def employee_attendance_detail(request, employee_id):
    """View a specific employee's complete attendance history"""
    
    # 1. Validate General Access
    if request.user.role not in ['manager', 'hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('employee-dashboard')
        
    # 2. Get the specific employee we are trying to view
    target_employee = get_object_or_404(Employee, id=employee_id)
    
    # 3. Strict Security Check: Managers can only view their own team!
    if request.user.role == 'manager':
        current_employee = Employee.objects.get(user=request.user)
        if target_employee.reporting_manager != current_employee:
            messages.error(request, 'Access Denied: You can only view your direct team members.')
            return redirect('view-team-attendance')

    # 4. Fetch all attendance records for this specific employee
    attendance_records = Attendance.objects.filter(
        user=target_employee.user
    ).order_by('-date')
    
    year_filter = request.GET.get('year')
    month_filter = request.GET.get('month')

    if year_filter:
        attendance_records = attendance_records.filter(date__year=year_filter)

    if month_filter:
        attendance_records = attendance_records.filter(date__month=month_filter)

    total_present = attendance_records.filter(login_time__isnull=False).count()
    total_absent = attendance_records.filter(login_time__isnull=True).count()

    context = {
        'target_employee': target_employee,
        'attendance_records': attendance_records,
        'total_present': total_present, 
        'total_absent': total_absent,
        'month_filter': month_filter,   
    }
    return render(request, 'attendance/employee_attendance_detail.html', context)

@login_required(login_url='login')
def view_team_attendance(request):
    """HR & Manager: View attendance records based on role access"""
    
    # 1. Validate Access
    if request.user.role not in ['manager', 'hr', 'admin']:
        messages.error(request, 'Access denied. You do not have permission to view this page.')
        return redirect('employee-dashboard')
    
    try:
        current_employee = Employee.objects.get(user=request.user)
        
        # ==========================================
        # 2. ROLE-BASED DATA ACCESS 
        # ==========================================
        if request.user.role in ['hr', 'admin']:
            target_employees = Employee.objects.all()
        else:
            target_employees = Employee.objects.filter(reporting_manager=current_employee)
        
        # ==========================================
        # 3. HANDLE FILTERS (Name Search & Date)
        # ==========================================
        search_name = request.GET.get('search_name', '').strip()
        
        if search_name:
            target_employees = target_employees.filter(
                Q(user__first_name__icontains=search_name) | 
                Q(user__last_name__icontains=search_name) |
                Q(employee_id__icontains=search_name)
            )

        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        today = timezone.now().date()
        
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = today.replace(day=1) 
            
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = today

        # ==========================================
        # 4. FETCH FILTERED RECORDS
        # ==========================================
        target_users = [emp.user for emp in target_employees]
        attendance_records = Attendance.objects.filter(
            user__in=target_users,
            date__range=[start_date, end_date]
        ).select_related('user').order_by('-date', 'user__first_name')

        user_to_employee = {emp.user.id: emp for emp in target_employees}

        # ==========================================
        # 5. CALCULATE SUMMARIES
        # ==========================================
        summary = {
            'present_days': 0, 'absent_days': 0, 'late_days': 0, 'total_hours': 0.0
        }
        
        employee_summaries_dict = {
            emp.id: {
                'employee': emp, 'present_days': 0, 'absent_days': 0, 
                'late_days': 0, 'total_hours': 0.0, 'average_hours': 0.0
            } for emp in target_employees
        }

        for record in attendance_records:
            # Safe fetch from dictionary in case of orphaned records
            record.employee = user_to_employee.get(record.user_id)
            if not record.employee:
                continue 
                
            emp_id = record.employee.id
            
            if record.login_time:
                summary['present_days'] += 1
                employee_summaries_dict[emp_id]['present_days'] += 1
                
                if record.login_time.time() > dt.time(9, 30):
                    summary['late_days'] += 1
                    employee_summaries_dict[emp_id]['late_days'] += 1
            else:
                summary['absent_days'] += 1
                employee_summaries_dict[emp_id]['absent_days'] += 1
                
            if record.login_time and record.logout_time:
                time_difference = record.logout_time - record.login_time
                hours = time_difference.total_seconds() / 3600.0
                
                summary['total_hours'] += hours
                employee_summaries_dict[emp_id]['total_hours'] += hours

        employee_summaries = []
        for es in employee_summaries_dict.values():
            if es['present_days'] > 0:
                es['average_hours'] = es['total_hours'] / es['present_days']
            employee_summaries.append(es)

        # ==========================================
        # 6. PAGINATION
        # ==========================================
        paginator = Paginator(attendance_records, 10) 
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        # ==========================================
        # 7. BUILD CONTEXT
        # ==========================================
        context = {
            'start_date': start_date,
            'end_date': end_date,
            'summary': summary,
            'attendance_records': page_obj, 
            'page_obj': page_obj,           
            'is_paginated': page_obj.has_other_pages(),
            'employee_summaries': employee_summaries,
            'team_members': target_employees, 
        }
        
        # ==========================================
        # 8. GUARANTEED RETURNS (Role-Based)
        # ==========================================
        if request.user.role in ['hr', 'admin']:
            return render(request, 'attendance/employee_attendance.html', context)
        else:
            return render(request, 'attendance/team_attendance.html', context)
            
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found')
        return redirect('employee-dashboard')