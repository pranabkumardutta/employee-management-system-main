from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.core.paginator import Paginator
from django.urls import reverse
from .models import *
from attendance.models import Attendance
from leave.models import Leave
from feedback.models import Query
from datetime import date, datetime
import calendar
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.contrib.auth import get_user_model


User = get_user_model()

 
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model

User = get_user_model()


# ============================================================
# ADMIN LOGIN
# ============================================================

def admin_login(request):

    if request.user.is_authenticated and request.user.is_superuser:
        return redirect('admin-dashboard')

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(
                request,
                'Please enter username and password.'
            )
            return render(request, 'accounts/admin_login.html')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            if user.is_superuser:
                login(request, user)
                return redirect('admin-dashboard')

            messages.error(
                request,
                'You do not have administrator access.'
            )

        else:
            messages.error(
                request,
                'Invalid admin username or password.'
            )

    return render(request, 'accounts/admin_login.html')


# ============================================================
# ADMIN DASHBOARD
# ============================================================

 


@login_required
def admin_dashboard(request):

    if not request.user.is_superuser:
        return redirect('login')

    pending_requests = ApprovalRequest.objects.filter(
        status='PENDING'
    ).count()

    total_users = User.objects.count()

    total_hr = User.objects.filter(role='hr').count()

    total_managers = User.objects.filter(role='manager').count()

    total_employees = User.objects.filter(role='employee').count()

    total_admins = User.objects.filter(is_superuser=True).count()

    active_users = User.objects.filter(is_active=True).count()

    inactive_users = User.objects.filter(is_active=False).count()

    recent_users = User.objects.order_by('-date_joined')[:10]

    context = {
        'total_users': total_users,
        'total_hr': total_hr,
        'total_managers': total_managers,
        'total_employees': total_employees,
        'total_admins': total_admins,
        'active_users': active_users,
        'inactive_users': inactive_users,
        'recent_users': recent_users,
        'pending_requests': pending_requests,
    }

    return render(
        request,
         'accounts/admin_dashboard.html',
        context
    )


# ============================================================
# ADMIN LOGOUT
# ============================================================

@login_required(login_url='admin-login')
def admin_logout(request):

    logout(request)

    return redirect('admin-login')
 
         

def login_view(request):
    # If user is already authenticated, redirect to appropriate dashboard
    if request.user.is_authenticated:
        if request.user.role == 'hr':
            return redirect('hr-dashboard')
        elif request.user.role == 'manager':
            return redirect('manager-dashboard')
        else:
            return redirect('employee-dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        if not email or not password:
            messages.error(request, 'Please provide both email and password')
            return render(request, 'accounts/login.html')

        try:
         user = User.objects.get(email=email)
         user = authenticate(
             request,
             username=email,
             password=password
    )
        except User.DoesNotExist:
            user = None
        
        # Try to authenticate with email
         
        
        if user is not None:
            # Log out any existing user to prevent session overlap
            logout(request)
            login(request, user)
            # Redirect based on role
            if user.role == 'hr':
                return redirect('hr-dashboard')
            elif user.role == 'manager':
                return redirect('manager-dashboard')
            else:
                return redirect('employee-dashboard')
        else:
            messages.error(request, 'Invalid email or password')
    # For GET requests, render with no-cache headers to prevent CSRF token caching
    response = render(request, 'accounts/login.html')
    if request.method == 'GET':
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
    return response

# Logout View
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required(login_url='login')
def view_profile(request):
    """View and update user profile (limited fields)"""
    try:
        employee = Employee.objects.get(user=request.user)
        has_employee_profile = True
    except Employee.DoesNotExist:
        employee = None
        has_employee_profile = False
    
    if request.method == 'POST':
        # Handle profile picture upload
        if 'profile_picture' in request.FILES:
            request.user.profile_picture = request.FILES['profile_picture']
            request.user.save()
            messages.success(request, 'Profile picture updated successfully!')
            return redirect('view-profile')
        
        # Handle other profile updates
        if has_employee_profile:
            # Update employee fields
            employee.phone_number = request.POST.get('phone_number', employee.phone_number)
            employee.save()
            messages.success(request, 'Profile updated successfully!')
        else:
            # For users without employee profiles (like HR), just show success
            messages.success(request, 'Profile updated successfully!')
        return redirect('view-profile')
    
    context = {
        'employee': employee,
        'user': request.user,
        'has_employee_profile': has_employee_profile,
    }
    return render(request, 'accounts/profile.html', context)

#------------NOTIFICATION SYSTEM-------------------#
def wishes():
    today = timezone.now().date()
    
    # --- Check Birthdays ---
    birthdays = Employee.objects.filter(date_of_birth__month=today.month, date_of_birth__day=today.day)
    
    for emp in birthdays:
        already_wished = Notification.objects.filter(
            recipient=emp.user, notification_type='BIRTHDAY', created_at__date=today
        ).exists()

        if not already_wished:
            plain_text_message = f"Happy Birthday {emp.user.first_name}! Wishing you a fantastic day."
            
            # 1. Create Dashboard Notification
            Notification.objects.create(
                recipient=emp.user, notification_type='BIRTHDAY', message=plain_text_message
            )
            
            # 2. Render HTML Email Template
            html_content = render_to_string('emails/birthday.html', {'name': emp.user.first_name})
            
            # 3. Send Email Notification
            send_mail(
                subject=f"Happy Birthday, {emp.user.first_name}! 🎉",
                message=plain_text_message, 
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[emp.user.email],
                fail_silently=False,
                html_message=html_content 
            )

    # --- Check Anniversaries ---
    anniversaries = Employee.objects.filter(
        date_of_joining__month=today.month, date_of_joining__day=today.day
    ).exclude(date_of_joining__year=today.year)
    
    for emp in anniversaries:
        already_wished = Notification.objects.filter(
            recipient=emp.user, notification_type='ANNIVERSARY', created_at__date=today
        ).exists()

        if not already_wished:
            years = today.year - emp.date_of_joining.year
            plain_text_message = f"Happy Work Anniversary! Thank you for {years} great years."
            
            # 1. Create Dashboard Notification
            Notification.objects.create(
                recipient=emp.user, notification_type='ANNIVERSARY', message=plain_text_message
            )
            
            # 2. Render HTML Email Template
            html_content = render_to_string('emails/anniversary.html', {
                'name': emp.user.first_name, 
                'years': years
            })
            
            # 3. Send Email Notification
            send_mail(
                subject=f"Happy Work Anniversary, {emp.user.first_name}! 🚀",
                message=plain_text_message, # Fallback
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[emp.user.email],
                fail_silently=False,
                html_message=html_content
            )


@login_required(login_url='login')
def view_team_members(request):
    """Reporting Manager: View team members"""
    if request.user.role != 'manager':
        messages.error(request, 'Access denied. Only reporting managers can view this page.')
        return redirect('employee-dashboard')
    
    try:
        manager_employee = Employee.objects.get(user=request.user)
        team_members = Employee.objects.filter(reporting_manager=manager_employee).select_related('user')
        
        context = {
            'team_members': team_members,
            'manager': manager_employee,
        }
        return render(request, 'accounts/team_members.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found')
        return redirect('employee-dashboard')


@login_required(login_url='login')
def employee_dashboard(request):
    """Employee Dashboard"""
    today = timezone.localdate()
    attendance_today = Attendance.objects.filter(user=request.user, date=today).first()

    wishes()
    unread_notifications = request.user.notifications.filter(is_read=False)
    
    # Create simple boolean flags for the HTML template
    has_punched_in = attendance_today is not None
    has_punched_out = attendance_today.logout_time is not None if attendance_today else False
    
    # Get recent leave requests
    from leave.models import Leave
    recent_leaves = Leave.objects.filter(user=request.user).order_by('-id')[:3]
    
    # Get recent queries
    from feedback.models import Query
    recent_queries = Query.objects.filter(user=request.user).order_by('-id')[:3]
    
    context = {
        'has_punched_in': has_punched_in,
        'has_punched_out': has_punched_out,
        'attendance_today': attendance_today,
        'recent_leaves': recent_leaves,
        'recent_queries': recent_queries,
        'notifications': unread_notifications,
        'notification_count': unread_notifications.count(),
    }
    return render(request, 'accounts/employee_dashboard.html', context)


@login_required(login_url='login')
def manager_dashboard(request):
    """Reporting Manager Dashboard"""
    if request.user.role != 'manager':
        messages.error(request, 'Access denied. Only reporting managers can view this page.')
        return redirect('employee-dashboard')
    
    wishes()
    unread_notifications = request.user.notifications.filter(is_read=False)
    
    try:
        manager_employee = Employee.objects.get(user=request.user)
        
        # Get team statistics
        team_members = Employee.objects.filter(reporting_manager=manager_employee)
        team_size = team_members.count()
        
        # Get pending leave requests from team
        from leave.models import Leave
        pending_leaves = Leave.objects.filter(
            user__employee_profile__reporting_manager=manager_employee,
            status='pending'
        ).count()
        
        # Get open queries from team
        from feedback.models import Query
        open_queries = Query.objects.filter(
            user__employee_profile__reporting_manager=manager_employee,
            status='open'
        ).count()
        
        # Recent team activities
        recent_leaves = Leave.objects.filter(
            user__employee_profile__reporting_manager=manager_employee
        ).select_related('user').order_by('-id')[:5]
        
        context = {
            'manager': manager_employee,
            'team_size': team_size,
            'pending_leaves': pending_leaves,
            'open_queries': open_queries,
            'recent_leaves': recent_leaves,
            'notifications': unread_notifications,
        'notification_count': unread_notifications.count(),
        }
        return render(request, 'accounts/manager_dashboard.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee profile not found')
        return redirect('employee-dashboard')


# ==================== HR/ADMIN VIEWS ====================

@login_required(login_url='login')
def hr_dashboard(request):
    """HR/Admin Dashboard"""
    if request.user.role != 'hr':
        messages.error(request, 'Access denied. Only HR/Admin can view this page.')
        return redirect('employee-dashboard')
    
    wishes()
    # unread_notifications = request.user.notifications.filter(is_read=False)
    today = timezone.now().date()
    
    # 2. Filter notifications for the logged-in user that were created ONLY TODAY
    notifications = Notification.objects.filter(
        recipient=request.user,
        created_at__date=today   # <--- THIS IS THE MAGIC LINE
    ).order_by('-created_at')
    
    # Ensure HR user has an Employee record
    try:
        hr_employee = Employee.objects.get(user=request.user)
    except Employee.DoesNotExist:
        hr_employee = Employee.objects.create(
            user=request.user,
            employee_id=f"HR{request.user.id:04d}",
            department="Human Resources",
            designation="HR/Admin",
            date_of_joining=timezone.now().date(),
            status='active'
        )
    
    # Get summary statistics
    total_employees = Employee.objects.count()
    active_employees = Employee.objects.filter(status='active').count()
    inactive_employees = Employee.objects.filter(status='inactive').count()
    
    # Recent leave requests
    from leave.models import Leave
    recent_leaves = Leave.objects.select_related('user').order_by('-id')[:10]
    
    # Recent queries
    from feedback.models import Query
    recent_queries = Query.objects.select_related('user').order_by('-id')[:10]
    
    context = {
        'total_employees': total_employees,
        'active_employees': active_employees,
        'inactive_employees': inactive_employees,
        'recent_leaves': recent_leaves,
        'recent_queries': recent_queries,
        'hr_employee': hr_employee,  # Include HR's employee record
        'notifications': notifications,
        'notification_count': notifications.count(),
    }
    return render(request, 'accounts/hr_dashboard.html', context)


@login_required(login_url='login')
def manage_employees(request):
    """HR/Admin: View all employees"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can view this page.')
        return redirect('employee-dashboard')
    
    employees = Employee.objects.select_related('user', 'reporting_manager').all()

    #apply filters
    search = request.GET.get('search')
    role = request.GET.get('role')
    status = request.GET.get('status')

    if search:
        employees = employees.filter(user__first_name__icontains=search) | employees.filter(user__last_name__icontains=search) | employees.filter(user__email__icontains=search)
    
    if role:
        employees = employees.filter(user__role=role)
    
    if status:
        employees = employees.filter(status=status)
    
    # Pagination
    paginator = Paginator(employees, 10)  # Show 10 employees per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'employees': page_obj,
    }
    return render(request, 'accounts/manage_employees.html', context)



from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, Employee


@receiver(post_save, sender=User)
def create_employee_profile(sender, instance, created, **kwargs):

    if created and instance.role in ['employee', 'manager', 'hr']:

        # Generate unique employee ID
        if instance.role == 'employee':
            prefix = 'EMP'
        elif instance.role == 'manager':
            prefix = 'MGR'
        else:
            prefix = 'HR'

        employee_id = f"{prefix}{instance.id:04d}"

        Employee.objects.create(
            user=instance,
            employee_id=employee_id,
            department='Not Assigned',
            designation=instance.get_role_display(),
            date_of_joining=instance.date_joined.date(),
            status='active',
        )


 


@login_required(login_url='login')
def add_employee(request):
    """HR/Admin: Add new employee"""

    # Only HR and Admin can access
    if request.user.role not in ['hr', 'admin']:
        messages.error(
            request,
            'Access denied. Only HR/Admin can perform this action.'
        )
        return redirect('employee-dashboard')

    # Get managers for dropdown
    managers = Employee.objects.filter(
        user__role='manager'
    )

    if request.method == 'POST':

        # -----------------------------
        # Get form data
        # -----------------------------

        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        role = request.POST.get('role')
        employee_id = request.POST.get('employee_id')
        phone = request.POST.get('phone')
        department = request.POST.get('department')
        designation = request.POST.get('designation')
        join_date = request.POST.get('join_date')
        address = request.POST.get('address')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        reporting_manager_id = request.POST.get('reporting_manager')
        date_of_birth = request.POST.get('date_of_birth')

        # -----------------------------
        # Validation
        # -----------------------------

        if not all([
            email,
            first_name,
            last_name,
            role,
            department,
            designation,
            phone,
            join_date,
            password,
            date_of_birth
        ]):
            messages.error(
                request,
                'Required fields are missing.'
            )
            return redirect('add-employee')

        # Password confirmation
        if password != confirm_password:
            messages.error(
                request,
                'Passwords do not match.'
            )
            return redirect('add-employee')

        # Email check
        if User.objects.filter(email=email).exists():
            messages.error(
                request,
                'Email already exists.'
            )
            return redirect('add-employee')

        # Employee ID check
        if employee_id and Employee.objects.filter(
            employee_id=employee_id
        ).exists():

            messages.error(
                request,
                'Employee ID already exists.'
            )
            return redirect('add-employee')

        # -----------------------------
        # Reporting manager
        # -----------------------------

        reporting_manager_id = (
            int(reporting_manager_id)
            if reporting_manager_id
            else None
        )

        # -----------------------------
        # ADMIN
        # -----------------------------

        if request.user.role == 'admin':

            try:

                # Create User
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    role=role,
                     
                )

                # Signal creates Employee profile
                employee = Employee.objects.get(
                    user=user
                )

                # Update Employee profile
                employee.employee_id = employee_id
                employee.phone_number = phone
                employee.department = department
                employee.designation = designation
                employee.date_of_joining = join_date
                employee.date_of_birth = date_of_birth
                employee.address = address

                # Reporting manager
                if reporting_manager_id:

                    try:

                        reporting_manager = Employee.objects.get(
                            id=reporting_manager_id
                        )

                        employee.reporting_manager = (
                            reporting_manager
                        )

                    except Employee.DoesNotExist:
                        pass

                employee.save()

                messages.success(
                    request,
                    f'Employee {first_name} {last_name} '
                    f'added successfully.'
                )

                return redirect('manage-employees')

            except Exception as e:

                messages.error(
                    request,
                    f'Error creating employee: {str(e)}'
                )

                return redirect('add-employee')

        # -----------------------------
        # HR
        # -----------------------------

        if request.user.role == 'hr':

            # Store form data for Admin approval
            employee_data = {
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
                'role': role,
                'employee_id': employee_id,
                'phone': phone,
                'department': department,
                'designation': designation,
                'join_date': join_date,
                'address': address,
                'password': password,
                'date_of_birth': date_of_birth,
                'reporting_manager_id': reporting_manager_id,
            }

            # Create approval request
            ApprovalRequest.objects.create(
                requested_by=request.user,
                action='CREATE',
                model_name='Employee',
                data=employee_data,
                reason='HR requested to create a new employee.'
            )

            messages.success(
                request,
                'Employee creation request sent to Admin '
                'for approval.'
            )

            return redirect('manage-employees')

    # -----------------------------
    # GET request
    # -----------------------------

    context = {
        'managers': managers,
    }

    return render(
        request,
        'accounts/add_employee.html',
        context
    )

@login_required(login_url='login')
def view_employee(request, employee_id):
    """HR/Manager: View employee details"""
    try:
        employee = Employee.objects.select_related('user', 'reporting_manager').get(id=employee_id)
        
        # Allow HR and Admin to view any employee, Managers to view their team members
        if request.user.role not in ['hr', 'admin']:
            pass  # HR can view all employees
        elif request.user.role == 'manager':
            # Check if employee is in the manager's team
            manager_employee = request.user.employee_profile
            if employee.reporting_manager != manager_employee and employee != manager_employee:
                messages.error(request, 'Access denied. You can only view your team members.')
                return redirect('employee-dashboard')
        else:
            messages.error(request, 'Access denied.')
            return redirect('employee-dashboard')
        
        # Calculate leave balance (assuming 30 days annual leave)
        current_year = date.today().year
        approved_leaves = Leave.objects.filter(
            user=employee.user,
            status='approved',
            start_date__year=current_year
        )
        used_days = 0
        for leave in approved_leaves:
            delta = leave.end_date - leave.start_date
            used_days += delta.days + 1  # inclusive days
        annual_entitlement = 30
        leave_balance = max(0, annual_entitlement - used_days)
        
        # Calculate monthly attendance
        current_month = datetime.now().month
        current_year = datetime.now().year
        monthly_records = Attendance.objects.filter(
            user=employee.user,
            date__year=current_year,
            date__month=current_month,
            login_time__isnull=False
        )
        present_days = monthly_records.count()
        # Approximate total working days in month so far
        total_days_in_month = calendar.monthrange(current_year, current_month)[1]
        today = date.today()
        total_days = min(today.day, total_days_in_month)  # up to today
        monthly_attendance = {'present_days': present_days, 'total_days': total_days}
        
        # Open queries
        open_queries = Query.objects.filter(user=employee.user, status='open').count()
        
        # Team members if manager
        team_members = []
        if employee.user.role == 'manager':
            team_members = Employee.objects.filter(reporting_manager=employee)
        
        # Recent activities (last 10 combined attendance and leave records)
        recent_activities = []
        recent_attendance = Attendance.objects.filter(user=employee.user).order_by('-date')[:5]
        for att in recent_attendance:
            recent_activities.append({
                'type': 'attendance',
                'title': f'Attendance on {att.date}',
                'description': f'Logged in at {att.login_time}, logged out at {att.logout_time}',
                'date': att.date
            })
        recent_leaves = Leave.objects.filter(user=employee.user).order_by('-start_date')[:5]
        for leave in recent_leaves:
            recent_activities.append({
                'type': 'leave',
                'title': f'Leave from {leave.start_date} to {leave.end_date}',
                'description': leave.reason,
                'date': leave.start_date
            })
        # Sort by date descending
        recent_activities.sort(key=lambda x: x['date'], reverse=True)
        recent_activities = recent_activities[:10]
        
        context = {
            'employee': employee,
            'leave_balance': leave_balance,
            'monthly_attendance': monthly_attendance,
            'open_queries': open_queries,
            'team_members': team_members,
            'recent_activities': recent_activities,
        }
        return render(request, 'accounts/view_employee.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def view_employee_attendance(request, employee_id):
    """HR/Manager: View specific employee attendance history"""
    try:
        employee = Employee.objects.select_related('user', 'reporting_manager').get(id=employee_id)
        
        # 1. Role Authorization
        if request.user.role not in ['hr', 'admin']:
            pass
        elif request.user.role == 'manager':
            # Safely get manager profile 
            manager_employee = getattr(request.user, 'employee_profile', None)
            if employee.reporting_manager != manager_employee and employee != manager_employee:
                messages.error(request, 'Access denied. You can only view your team members.')
                return redirect('employee-dashboard')
        else:
            messages.error(request, 'Access denied.')
            return redirect('employee-dashboard')
        
        # 2. Historical Data & Stats Calculation
        attendance_records = Attendance.objects.filter(user=employee.user).order_by('-date')
        complete_days_count = attendance_records.filter(login_time__isnull=False, logout_time__isnull=False).count()
        total_days = attendance_records.count()
        attendance_percentage = int((complete_days_count / total_days) * 100) if total_days else 0
        
        avg_hours_per_day = 0
        if complete_days_count:
            avg_hours_per_day = round(
                sum([record.total_working_hours or 0 for record in attendance_records]) / complete_days_count,
                2
            )

        # 3. THE FIX: Fetch real data for TODAY instead of hardcoding 'None'
        today = timezone.localdate()
        attendance_today = Attendance.objects.filter(user=employee.user, date=today).first()


        context = {
            'employee': employee,
            'attendance_records': attendance_records,
            'viewing_employee': True,
            
            # Now the template gets the actual live data!
            'attendance_today': attendance_today,
            'has_punched_in': bool(attendance_today and attendance_today.login_time),
            'has_punched_out': bool(attendance_today and attendance_today.logout_time),
            
            'complete_days_count': complete_days_count,
            'attendance_percentage': attendance_percentage,
            'avg_hours_per_day': avg_hours_per_day,
        }
        return render(request, 'attendance/records.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')
    


@login_required(login_url='login')
def view_employee_leave_history(request, employee_id):
    """HR/Manager: View leave history for a specific employee"""
    try:
        employee = Employee.objects.select_related('user', 'reporting_manager').get(id=employee_id)
        
        if request.user.role in ['hr', 'admin']:
            pass
        elif request.user.role == 'manager':
            manager_employee = request.user.employee_profile
            if employee.reporting_manager != manager_employee and employee != manager_employee:
                messages.error(request, 'Access denied. You can only view your team members.')
                return redirect('employee-dashboard')
        else:
            messages.error(request, 'Access denied.')
            return redirect('employee-dashboard')
        
        from leave.models import Leave
        leave_requests = Leave.objects.filter(user=employee.user).order_by('-id')
        pending_count = leave_requests.filter(status='pending').count()
        approved_count = leave_requests.filter(status='approved').count()
        rejected_count = leave_requests.filter(status='rejected').count()
        
        context = {
            'employee': employee,
            'leave_requests': leave_requests,
            'pending_count': pending_count,
            'approved_count': approved_count,
            'rejected_count': rejected_count,
            'viewing_employee': True,
        }
        return render(request, 'leave/leave_status.html', context)
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def view_employee_queries(request, employee_id):
    """HR/Manager: View query history for a specific employee"""
    try:
        employee = Employee.objects.select_related('user', 'reporting_manager').get(id=employee_id)
        
        if request.user.role == 'hr':
            pass
        elif request.user.role == 'manager':
            manager_employee = request.user.employee_profile
            if employee.reporting_manager != manager_employee and employee != manager_employee:
                messages.error(request, 'Access denied. You can only view your team members.')
                return redirect('employee-dashboard')
        else:
            messages.error(request, 'Access denied.')
            return redirect('employee-dashboard')
        
        from feedback.models import Query
        queries = Query.objects.filter(user=employee.user).order_by('-id')
        open_count = queries.filter(status='open').count()
        in_progress_count = queries.filter(status='in_progress').count()
        resolved_count = queries.filter(status='resolved').count()
        
        context = {
            'employee': employee,
            'queries': queries,
            'open_count': open_count,
            'in_progress_count': in_progress_count,
            'resolved_count': resolved_count,
            'viewing_employee': True,
        }
        return render(request, 'feedback/query_status.html', context)
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def edit_employee(request, employee_id):
    """HR/Admin: Edit employee details"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        employee = Employee.objects.select_related('user').get(id=employee_id)
        
        if request.method == 'POST':
            # Update user fields
            employee.user.first_name = request.POST.get('first_name', employee.user.first_name)
            employee.user.last_name = request.POST.get('last_name', employee.user.last_name)
            employee.user.role = request.POST.get('role', employee.user.role)
            employee.user.save()
            
            # Update employee fields
            employee.phone_number = request.POST.get('phone_number', employee.phone_number)
            employee.department = request.POST.get('department', employee.department)
            employee.designation = request.POST.get('designation', employee.designation)
            employee.status = request.POST.get('status', employee.status)
            
            salary = request.POST.get('salary')
            if salary:
                employee.salary = salary
            
            reporting_manager_id = request.POST.get('reporting_manager')
            if reporting_manager_id:
                try:
                    reporting_manager = Employee.objects.get(id=reporting_manager_id)
                    employee.reporting_manager = reporting_manager
                except Employee.DoesNotExist:
                    employee.reporting_manager = None
            else:
                employee.reporting_manager = None
            
            employee.save()
            
            messages.success(request, f'Employee {employee.user.get_full_name()} updated successfully.')
            return redirect('manage-employees')
        
        # Get available reporting managers (exclude self)
        managers = Employee.objects.filter(user__role='manager').exclude(id=employee.id)
        
        context = {
            'employee': employee,
            'managers': managers,
        }
        return render(request, 'accounts/edit_employee.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def delete_employee(request, employee_id):
    """HR/Admin: Delete employee (soft delete by setting status to inactive)"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        employee = Employee.objects.get(id=employee_id)
        
        if request.method == 'POST':
            # Soft delete - set status to inactive
            employee.status = 'inactive'
            employee.save()
            
            messages.success(request, f'Employee {employee.user.get_full_name()} has been deactivated.')
            return redirect('manage-employees')
        
        context = {
            'employee': employee,
        }
        return render(request, 'accounts/delete_employee.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def activate_employee(request, employee_id):
    """HR/Admin: Activate employee (set status to active)"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        employee = Employee.objects.get(id=employee_id)
        
        # Set status to active
        employee.status = 'active'
        employee.save()
        
        messages.success(request, f'Employee {employee.user.get_full_name()} has been activated.')
        return redirect('manage-employees')
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


@login_required(login_url='login')
def assign_reporting_manager(request, employee_id):
    """HR/Admin: Assign reporting manager to employee"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        employee = Employee.objects.select_related('user', 'reporting_manager').get(id=employee_id)
        
        if request.method == 'POST':
            manager_id = request.POST.get('reporting_manager')
            
            if manager_id:
                try:
                    manager = Employee.objects.get(id=manager_id, user__role='manager')
                    employee.reporting_manager = manager
                    employee.save()
                    messages.success(request, f'Reporting manager assigned successfully to {employee.user.get_full_name()}.')
                except Employee.DoesNotExist:
                    messages.error(request, 'Invalid reporting manager selected.')
            else:
                employee.reporting_manager = None
                employee.save()
                messages.success(request, f'Reporting manager removed from {employee.user.get_full_name()}.')
            
            return redirect('manage-employees')
        
        # Get available managers
        managers = Employee.objects.filter(user__role='manager').exclude(id=employee.id)
        
        context = {
            'employee': employee,
            'managers': managers,
        }
        return render(request, 'accounts/assign_manager.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, 'Employee not found.')
        return redirect('manage-employees')


from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Avg, F, Q, ExpressionWrapper, fields
from django.db.models.functions import TruncMonth, Extract
import datetime

# Import your models (Better to keep these at the top of the file)
# from accounts.models import Employee, User
# from leave.models import Leave
# from feedback.models import Query
# from .models import Attendance

@login_required(login_url='login')
def hr_reports(request):
    """HR/Admin: Access comprehensive reports and analytics"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR and Admin can view analytics.')
        return redirect('employee-dashboard')
    
    today = timezone.localdate()
    six_months_ago = today - datetime.timedelta(days=180)

    # ==========================================
    # 1. EMPLOYEE & DEMOGRAPHIC STATS
    # ==========================================
    total_employees = Employee.objects.count() or 1 # Prevent division by zero
    
    # Role Distribution
    role_counts = {'employee': 0, 'manager': 0, 'hr': 0}
    for role_data in Employee.objects.values('user__role').annotate(count=Count('id')):
        role = role_data['user__role']
        if role in role_counts:
            role_counts[role] = role_data['count']
            
    role_stats = {
        'employee': role_counts['employee'],
        'manager': role_counts['manager'],
        'hr': role_counts['hr'],
        'employee_percentage': (role_counts['employee'] / total_employees) * 100,
        'manager_percentage': (role_counts['manager'] / total_employees) * 100,
        'hr_percentage': (role_counts['hr'] / total_employees) * 100,
    }

    # Department Distribution (Assuming Employee model has a 'department' field)
    department_stats = {}
    dept_query = Employee.objects.values('department').annotate(
        total=Count('id'),
        active=Count('id', filter=Q(user__is_active=True)),
        inactive=Count('id', filter=Q(user__is_active=False)),
    )
    for dept in dept_query:
        name = dept['department'] if dept['department'] else "Unassigned"
        department_stats[name] = {
            'total': dept['total'],
            'percentage': (dept['total'] / total_employees) * 100,
            'active': dept['active'],
            'inactive': dept['inactive'],
            'new_this_month': 0 # Replace with logic if you track join dates
        }

    # ==========================================
    # 2. LEAVE METRICS
    # ==========================================
    total_leaves = Leave.objects.count() or 1
    
    # Leave Types
    leave_type_data = []
    for lt in Leave.objects.values('leave_type').annotate(count=Count('id')):
        # Passing percentage dynamically via template doesn't work well in loops, 
        # so we calculate it here and pass it as a 3rd item in the tuple
        pct = (lt['count'] / total_leaves) * 100
        leave_type_data.append((lt['leave_type'], lt['count'], pct))

    # Monthly Leave Approvals (Last 6 months)
    monthly_stats = {}
    recent_leaves = Leave.objects.filter(start_date__gte=six_months_ago).annotate(
        month=TruncMonth('start_date')
    ).values('month', 'status').annotate(count=Count('id'))

    for item in recent_leaves:
        if not item['month']: continue
        month_name = item['month'].strftime('%b %Y')
        if month_name not in monthly_stats:
            monthly_stats[month_name] = {'total': 0, 'approved': 0, 'rejected': 0, 'pending': 0, 'avg_days': 0}
        
        status = item['status'].lower()
        count = item['count']
        monthly_stats[month_name]['total'] += count
        if status in monthly_stats[month_name]:
            monthly_stats[month_name][status] += count

    # Convert to list of tuples for the template
    leave_monthly_stats = [(k, v) for k, v in monthly_stats.items()]

    # ==========================================
    # 3. ATTENDANCE & HOURS (Assuming you have login/logout times)
    # ==========================================
    total_attendances = Attendance.objects.count() or 1
    
    # Example logic: Assume we determine status based on presence of login time
    present_count = Attendance.objects.filter(login_time__isnull=False).count()
    absent_count = Attendance.objects.filter(login_time__isnull=True).count() # Depends on how you track absentees
    late_count = 0 # Implement your specific late logic here
    
    attendance_summary = {
        'present_days': present_count,
        'absent_days': absent_count,
        'late_days': late_count,
        'present_percentage': (present_count / total_attendances) * 100,
        'absent_percentage': (absent_count / total_attendances) * 100,
        'late_percentage': (late_count / total_attendances) * 100,
        
        # Monthly aggregates
        'working_days': 22, # Mock value, calculate based on current month
        'avg_present': 92.5, 
        'total_hours': 1450.5,
        'avg_hours_per_day': 8.2
    }

    # ==========================================
    # 4. QUERIES / HELPDESK
    # ==========================================
    total_queries = Query.objects.count() or 1
    open_count = Query.objects.filter(status__in=['open', 'in_progress']).count()
    resolved_count = Query.objects.filter(status='resolved').count()
    
    query_summary = {
        'total_queries': total_queries,
        'open_queries': open_count,
        'resolution_rate': (resolved_count / total_queries) * 100,
        'avg_resolution_time': 1.5 # Mock: Calculate exact time diff if you have resolved_at timestamps
    }

    query_category_data = []
    for qc in Query.objects.values('category').annotate(count=Count('id')):
        pct = (qc['count'] / total_queries) * 100
        query_category_data.append((qc['category'], qc['count'], pct))

    # ==========================================
    # CONTEXT INJECTION
    # ==========================================
    context = {
        # Employee
        'department_stats': department_stats,
        'role_stats': role_stats,
        
        # Leave
        'leave_type_data': leave_type_data,
        'leave_monthly_stats': leave_monthly_stats,
        'leave_trend_data': [(k, v['total']) for k, v in monthly_stats.items()], # Extracted for chart/table
        
        # Attendance
        'attendance_summary': attendance_summary,
        'working_hours_distribution': [('8-9 Hours', 45), ('9-10 Hours', 20), ('< 8 Hours', 5)], # Mock distribution
        'top_performers': [{'employee': 'John Doe', 'attendance_rate': 98.5}], # Mock data
        
        # Queries
        'query_summary': query_summary,
        'query_category_data': query_category_data,
        'resolution_time_distribution': [('< 24 Hrs', 50), ('1-3 Days', 30), ('> 3 Days', 5)] # Mock data
    }
    
    return render(request, 'accounts/hr_reports.html', context)


# ==================== FORGOT PASSWORD VIEWS ====================

def forgot_password_request(request):
    """
    Public view: Employee/Manager initiates password reset by entering email
    Creates a PasswordResetRequest with pending status
    """
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        
        if not email:
            messages.error(request, 'Please enter your email address.')
            return render(request, 'accounts/forgot_password.html')
        
        try:
            # Check if user exists and is employee/manager (not HR initiating from admin)
            user = User.objects.get(email=email, role__in=['employee', 'manager'])
            
            # Create or update password reset request
            reset_request, created = PasswordResetRequest.objects.get_or_create(
                user=user,
                status='pending'
            )
            
            message_text = 'We have received your password reset request. HR/Admin will send you a reset link shortly. Please check your email.'
            messages.success(request, message_text)
            
        except User.DoesNotExist:
            # Security: Show generic message even if email doesn't exist (prevent email enumeration)
            messages.success(request, 'If an account with that email exists, you will receive a password reset link shortly.' )
        
        return render(request, 'accounts/forgot_password_check_email.html', {'email': email})
    
    return render(request, 'accounts/forgot_password.html')


@login_required(login_url='login')
def password_reset_requests_list(request):
    """
    HR/Admin view: Dashboard showing all password reset requests
    Displays pending, sent, completed, and expired requests
    """
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can view this page.')
        return redirect('employee-dashboard')
    
    # Get all password reset requests
    reset_requests = PasswordResetRequest.objects.select_related('user').all().order_by('-created_at')
    
    # Apply filters
    status_filter = request.GET.get('status')
    search = request.GET.get('search')
    
    if status_filter:
        reset_requests = reset_requests.filter(status=status_filter)
    
    if search:
        reset_requests = reset_requests.filter(
            user__email__icontains=search
        ) | reset_requests.filter(
            user__get_full_name__icontains=search
        )
    
    # Pagination
    paginator = Paginator(reset_requests, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Count by status for stats
    pending_count = PasswordResetRequest.objects.filter(status='pending').count()
    sent_count = PasswordResetRequest.objects.filter(status='sent').count()
    completed_count = PasswordResetRequest.objects.filter(status='completed').count()
    expired_count = PasswordResetRequest.objects.filter(status='expired').count()
    
    context = {
        'reset_requests': page_obj,
        'pending_count': pending_count,
        'sent_count': sent_count,
        'completed_count': completed_count,
        'expired_count': expired_count,
        'status_filter': status_filter,
        'search': search,
    }
    return render(request, 'accounts/hr_reset_requests.html', context)


@login_required(login_url='login')
def hr_send_reset_link(request, request_id):
    """
    HR/Admin view: Send password reset link to employee/manager
    Generates token, sends email, updates request status to 'sent'
    """
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        reset_request = PasswordResetRequest.objects.get(id=request_id)
        
        # Check if already sent or completed
        if reset_request.status == 'completed':
            messages.warning(request, 'This password reset has already been completed.')
            return redirect('password-reset-requests')
        
        # Generate token
        from .token_utils import PasswordResetToken
        token = PasswordResetToken.generate_token(reset_request.user)
        
        # Build reset link
        reset_link = request.build_absolute_uri(
            reverse('reset-password-confirm', kwargs={
                'email': reset_request.user.email,
                'token': token
            })
        )
        
        # Send email
        from .email_utils import send_password_reset_email
        email_sent = send_password_reset_email(
            reset_request.user.email,
            reset_link,
            reset_request.user.get_full_name()
        )
        
        if email_sent:
            # Update request
            reset_request.token = token
            reset_request.status = 'sent'
            reset_request.sent_at = timezone.now()
            reset_request.expires_at = timezone.now() + timezone.timedelta(hours=24)
            reset_request.save()
            
            messages.success(request, f'Password reset link sent to {reset_request.user.email}')
        else:
            messages.error(request, 'Failed to send email. Please try again.')
        
        return redirect('password-reset-requests')
        
    except PasswordResetRequest.DoesNotExist:
        messages.error(request, 'Reset request not found.')
        return redirect('password-reset-requests')


def reset_password_confirm(request, email, token):
    """
    Public view: Employee/Manager resets password using token link
    Validates token, accepts new password, updates User model
    """
    try:
        user = User.objects.get(email=email)
        
        # Validate token
        from .token_utils import PasswordResetToken
        if not PasswordResetToken.validate_token(user, token):
            messages.error(request, 'Password reset link is invalid or has expired. Please request a new one.')
            return redirect('forgot-password')
        
        # Try to find the reset request for additional validation
        reset_request = PasswordResetRequest.objects.filter(
            user=user,
            token=token,
            status__in=['sent', 'pending']
        ).first()
        
        if reset_request and reset_request.expires_at and timezone.now() > reset_request.expires_at:
            reset_request.status = 'expired'
            reset_request.save()
            messages.error(request, 'Password reset link has expired (24 hours). Please request a new one.')
            return redirect('forgot-password')
        
        if request.method == 'POST':
            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()
            
            # Validation
            if not new_password or not confirm_password:
                messages.error(request, 'Please enter both password fields.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            if new_password != confirm_password:
                messages.error(request, 'Passwords do not match.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            if len(new_password) < 8:
                messages.error(request, 'Password must be at least 8 characters long.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            # Check password strength (at least one uppercase, one number)
            if not any(char.isupper() for char in new_password):
                messages.error(request, 'Password must contain at least one uppercase letter.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            if not any(char.isdigit() for char in new_password):
                messages.error(request, 'Password must contain at least one number.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            # Check if password is too similar to email
            if new_password.lower() == email.lower():
                messages.error(request, 'Password cannot be the same as your email address.')
                context = {'email': email, 'token': token}
                return render(request, 'accounts/reset_password.html', context)
            
            # Update password
            user.set_password(new_password)
            user.save()
            
            # Mark request as completed
            if reset_request:
                reset_request.mark_as_completed()
            
            messages.success(request, 'Your password has been reset successfully. You can now login with your new password.')
            return redirect('login')
        
        context = {
            'email': email,
            'token': token,
        }
        return render(request, 'accounts/reset_password.html', context)
        
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('login')

from .forms import DocumentRequest

@login_required
def hr_document_request(request):
    """HR requests multiple documents from a user"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'You are not authorised to perform this action.')
        return redirect('manage-document')

    if request.method == 'POST':
        form = DocumentRequest(request.POST)
        if form.is_valid():
            user = form.cleaned_data['user']
            documents = form.cleaned_data['documents']
            
            # Create ONE request for EACH selected document
            created_count = 0
            failed_count = 0
            
            for doc in documents:
                try:
                    HrRequestDocument.objects.create(
                        user=user,
                        document=doc
                    )
                    created_count += 1
                except Exception as e:
                    failed_count += 1
                    messages.warning(request, f"Could not request {doc.name}: {str(e)}")
            
            if created_count > 0:
                doc_names = ', '.join([d.name for d in documents])
                messages.success(
                    request, 
                    f"Successfully requested {created_count} document(s) ({doc_names}) from {user.get_full_name()}"
                )
            
            return redirect('manage-document')
    else:
        form = DocumentRequest()
    
    # Recent requests for display
    recent_requests = HrRequestDocument.objects.select_related('user', 'document').order_by('-requested_at')[:5]
    
    context = {
        'form': form,
        'recent_requests': recent_requests,
    }
    
    return render(request, 'accounts/request_document.html', context)

@login_required
def manage_document(request):
    """HR/Admin: manage_documents"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can view this page.')
        return redirect('employee-dashboard')
    
    documents = EmployeeDocument.objects.select_related('user',).order_by('-uploaded_at')

    #apply filters
    search = request.GET.get('search')
    role = request.GET.get('role')
    status = request.GET.get('status')

    if search:
        documents = documents.filter(user__first_name__icontains=search) | documents.filter(user__last_name__icontains=search) | documents.filter(user__email__icontains=search)
    
    if role:
        documents = documents.filter(user__role=role)
    
    if status:
        documents = documents.filter(status=status)
    
    # Pagination
    paginator = Paginator(documents, 10)  # Show 10 documents per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'documents': page_obj,
    }
    return render(request, 'accounts/manage_documents.html', context)


# ==================== DOCUMENT TYPE MANAGEMENT VIEWS ====================

@login_required
def manage_document_types(request):
    """HR/Admin: View all document types with pagination"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can view this page.')
        return redirect('employee-dashboard')
    
    documents = Document.objects.all().order_by('name')
    
    # Apply filters
    status_filter = request.GET.get('status')
    search = request.GET.get('search')
    
    if status_filter:
        documents = documents.filter(status=status_filter)
    
    if search:
        documents = documents.filter(name__icontains=search)
    
    # Pagination
    paginator = Paginator(documents, 10)  # Show 10 documents per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'documents': page_obj,
        'status_filter': status_filter,
        'search': search,
    }
    return render(request, 'accounts/manage_document_types.html', context)


@login_required
def add_document_type(request):
    """HR/Admin: Add new document type"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    if request.method == 'POST':
        from .forms import DocumentManagementForm
        form = DocumentManagementForm(request.POST)
        
        if form.is_valid():
            document = form.save()
            messages.success(request, f'Document type "{document.name}" added successfully.')
            return redirect('manage-document-types')
    else:
        from .forms import DocumentManagementForm
        form = DocumentManagementForm()
    
    context = {
        'form': form,
        'page_title': 'Add Document Type',
        'action': 'add',
    }
    return render(request, 'accounts/add_edit_document_type.html', context)


@login_required
def edit_document_type(request, doc_id):
    """HR/Admin: Edit existing document type"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        document = Document.objects.get(id=doc_id)
        
        if request.method == 'POST':
            from .forms import DocumentManagementForm
            form = DocumentManagementForm(request.POST, instance=document)
            
            if form.is_valid():
                document = form.save()
                messages.success(request, f'Document type "{document.name}" updated successfully.')
                return redirect('manage-document-types')
        else:
            from .forms import DocumentManagementForm
            form = DocumentManagementForm(instance=document)
        
        context = {
            'form': form,
            'document': document,
            'page_title': f'Edit Document Type: {document.name}',
            'action': 'edit',
        }
        return render(request, 'accounts/add_edit_document_type.html', context)
        
    except Document.DoesNotExist:
        messages.error(request, 'Document type not found.')
        return redirect('manage-document-types')


@login_required
def deactivate_document_type(request, doc_id):
    """HR/Admin: Deactivate document type (soft delete)"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        document = Document.objects.get(id=doc_id)
        
        if request.method == 'POST':
            # Set status to inactive
            document.status = 'inactive'
            document.save()
            
            messages.success(request, f'Document type "{document.name}" has been deactivated.')
            return redirect('manage-document-types')
        
        context = {
            'document': document,
        }
        return render(request, 'accounts/deactivate_document_type.html', context)
        
    except Document.DoesNotExist:
        messages.error(request, 'Document type not found.')
        return redirect('manage-document-types')


@login_required
def activate_document_type(request, doc_id):
    """HR/Admin: Activate document type"""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR/Admin can perform this action.')
        return redirect('employee-dashboard')
    
    try:
        document = Document.objects.get(id=doc_id)
        
        # Set status to active
        document.status = 'active'
        document.save()
        
        messages.success(request, f'Document type "{document.name}" has been activated.')
        return redirect('manage-document-types')
        
    except Document.DoesNotExist:
        messages.error(request, 'Document type not found.')
        return redirect('manage-document-types')
    

@login_required
def document_hub(request):
    # 1. Your existing query for HR requests
    all_my_requests = HrRequestDocument.objects.filter(user=request.user).order_by('-requested_at')
    
    # 2. ---> NEW QUERY <--- Fetch the actual files the user has uploaded
    my_uploaded_docs = EmployeeDocument.objects.filter(user=request.user).order_by('-uploaded_at')
    
    context = {
        'all_my_requests': all_my_requests,
        'my_uploaded_docs': my_uploaded_docs, # <-- Added to context
    }
    return render(request, 'accounts/document_hub.html', context)

from .forms import *

@login_required
def upload_requested_document(request, request_id):
    
    hr_request = get_object_or_404(HrRequestDocument, id=request_id, user=request.user)

    all_my_requests = HrRequestDocument.objects.filter(user=request.user).order_by('-requested_at')
    
    if hr_request.status in ['submitted', 'approved']:
        messages.warning(request, "This document has already been submitted.")
        return redirect('document-hub') 

    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            employee_doc = form.save(commit=False)
            employee_doc.user = request.user
            employee_doc.document = hr_request.document 
            employee_doc.save()

            hr_request.employee_document = employee_doc
            hr_request.status = 'submitted'             
            hr_request.submitted_at = timezone.now()    
            hr_request.save()

            messages.success(request, f"Successfully uploaded {hr_request.document.name}.")
            return redirect('document-hub') 
            
    else:
        form = DocumentUploadForm()

    context = {
        'form': form,
        'hr_request': hr_request,
        'all_my_requests': all_my_requests
    }
    
    return render(request, 'accounts/upload_document.html', context)
    

@login_required
def review_document(request, doc_id):
    # 1. Fetch the uploaded file (EmployeeDocument)
    employee_doc = get_object_or_404(EmployeeDocument, id=doc_id)
    
    # 2. Fetch the linked HR Request. 
    # Because you used related_name='request' in your OneToOneField, we can fetch it like this:
    hr_request = employee_doc.request
    
    if request.method == 'POST':
        form = DocumentApprovalForm(request.POST, instance=hr_request)
        
        if form.is_valid():
            # Get the Approve/Reject decision from the form
            decision = form.cleaned_data.get('decision')
            
            # 3. Update the HR Request
            hr_request = form.save(commit=False)
            hr_request.status = decision
            if decision == 'approved':
                hr_request.approved_at = timezone.now()
            hr_request.save()
            
            # 4. Sync the EmployeeDocument to match the HR Request
            employee_doc.status = decision
            employee_doc.remarks = hr_request.remarks
            employee_doc.save()
            
            messages.success(request, f"Document has been successfully {decision}.")
            return redirect('manage-document') # Change this to your exact manage documents URL name
            
    else:
        form = DocumentApprovalForm(instance=hr_request)
        
    context = {
        'form': form,
        'employee_doc': employee_doc,
        'hr_request': hr_request,
    }
    return render(request, 'accounts/review_document.html', context)

#------------------JOB POSTING-------------------#
def job_board(request):
    if request.user.is_authenticated and request.user.role in ['hr', 'admin']:
        jobs = JobPosting.objects.all().order_by('-created_at')
    else:
        jobs = JobPosting.objects.filter(is_active=True).order_by('-created_at')
        
    return render(request, 'accounts/job_board.html', {'jobs': jobs})

@login_required(login_url='login')
def toggle_job_status(request, job_id):
    """Allows HR to quickly activate or deactivate a job posting."""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    job = get_object_or_404(JobPosting, id=job_id)
    
    # Flip the boolean switch
    job.is_active = not job.is_active
    job.save()
    
    status = "activated" if job.is_active else "deactivated"
    messages.success(request, f"The position '{job.title}' has been {status}.")
    
    return redirect('job-board')



# 2. View for HR/Admin to post a new job
@login_required(login_url='login')
def create_job_posting(request):
    # Optional: Add role check here so only HR can access this
    if request.method == 'POST':
        form = JobPostingForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'New job posted successfully!')
            return redirect('job-board')
    else:
        form = JobPostingForm()
        
    return render(request, 'accounts/create_job.html', {'form': form})

from django.utils import timezone

@login_required(login_url='login')
def republish_job(request, job_id):
    """View to collect a new deadline and reactivate a job."""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    job = get_object_or_404(JobPosting, id=job_id)

    if request.method == 'POST':
        # Grab the date from our HTML form
        new_date = request.POST.get('last_date')
        
        if new_date:
            job.last_date = new_date
            job.is_active = True
            job.save()
            messages.success(request, f"'{job.title}' is now live with a new deadline!")
            return redirect('job-board')
        else:
            messages.error(request, "Please provide a valid date.")

    # We don't need a formal Django forms.py for a single date field, 
    # we can build it cleanly right in the HTML template!
    return render(request, 'accounts/republish_job.html', {'job': job})


from django.core.mail import EmailMultiAlternatives
# --- 2. Employee Refers a Candidate ---
@login_required(login_url='login')
def refer_candidate(request, job_id):
    job = get_object_or_404(JobPosting, id=job_id)

    if request.method == 'POST':
        form = ReferralForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.job_title = job
            current_employee = Employee.objects.get(user=request.user)
            application.refer = current_employee
            application.status = 'Pending_Resume' # Stalls the application
            application.save()
            
            # ... inside refer_candidate view, after application.save() ...

            # Generate the unique, clickable link
            completion_url = request.build_absolute_uri(
                reverse('complete-referral', args=[application.token])
            )
            
            try:
                subject = f"You've been referred for {job.title} at Our Company!"
                
                # Prepare email context
                context = {
                    'candidate_name': application.name,
                    'referrer_name': request.user.get_full_name(),
                    'job_title': job.title,
                    'completion_url': completion_url,
                }
                
                # Render HTML and plain text emails
                html_message = render_to_string('emails/referral.html', context)
                text_message = render_to_string('emails/referral.txt', context)
                
                # Create and send email
                email = EmailMultiAlternatives(
                    subject=subject,
                    body=text_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[application.email],
                )
                
                email.attach_alternative(html_message, "text/html")
                email.send(fail_silently=False)

                messages.success(request, f'Referral sent to {application.name}!')
                
            except Exception as e:
                print(f"Error sending referral email to {application.email}: {str(e)}")
                messages.warning(request, "Referral saved, but the email failed to send. Please contact IT.")
            
            
            return redirect('job-board')
    else:
        form = ReferralForm()
    
    context = {'form': form, 'job': job}

    return render(request, 'accounts/refer_candidate.html', context)

# --- 3. Candidate Clicks the Email Link ---
def complete_referral(request, token):
    # Find the application using the unique secure token
    application = get_object_or_404(JobApplicants, token=token)

    # Security check: Make sure they haven't already uploaded it
    if application.status != 'Pending_Resume':
        messages.info(request, 'This application has already been completed!')
        return redirect('login') # Or redirect to a generic "Thank you" page

    if request.method == 'POST':
        # Pass the existing application instance so we UPDATE it, not create a new one
        form = CandidateCompletionForm(request.POST, request.FILES, instance=application)
        if form.is_valid():
            app = form.save(commit=False)
            app.status = 'Pending' # Upgrades status so HR can now review it
            app.save()
            
            messages.success(request, 'Your resume has been submitted successfully!')
            return redirect('login') 
    else:
        form = CandidateCompletionForm(instance=application)

    return render(request, 'accounts/complete_referral.html', {'form': form, 'application': application})


@login_required(login_url='login')
def applicant_tracking(request):
    """HR View to see all completed applications and referrals"""
    
    # 1. Security Check: Only HR and Admin can access this page
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied. Only HR can view applications.')
        return redirect('job-board') # Or redirect to their normal dashboard
        
    # 2. Fetch the data
    # We use .exclude() to hide people who haven't clicked the email link yet
    applications = JobApplicants.objects.exclude(
        status='Pending_Resume'
    ).select_related('job_title', 'refer').order_by('-applied_at')
    
    # Optional: Count how many are waiting for review
    pending_count = applications.filter(status='Pending').count()

    context = {
        'applications': applications,
        'pending_count': pending_count,
    }
    
    return render(request, 'accounts/applicant_tracking.html', context)

@login_required(login_url='login')
def update_applicant_status(request, applicant_id, new_status):
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    applicant = get_object_or_404(JobApplicants, id=applicant_id)
    
    # Validate that the status being passed is actually a valid choice
    valid_statuses = [choice[0] for choice in JobApplicants.STATUS_CHOICES]
    if new_status in valid_statuses:
        applicant.status = new_status
        applicant.save()
        messages.success(request, f"{applicant.name}'s status updated to {new_status}.")
    else:
        messages.error(request, "Invalid status update.")
        
    return redirect('applicant-tracking')


@login_required(login_url='login')
def schedule_interview(request, applicant_id):
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    applicant = get_object_or_404(JobApplicants, id=applicant_id)

    if request.method == 'POST':
        form = ScheduleInterviewForm(request.POST)
        if form.is_valid():
            interview = form.save(commit=False)
            interview.applicant = applicant
            interview.save()
            
            applicant.status = 'Interview'
            applicant.save()
            
            # --- NEW EMAIL LOGIC STARTS HERE ---
            try:
                # 1. Prepare shared context data
                context = {
                    'candidate_name': applicant.name,
                    'job_title': applicant.job_title.title,
                    'interviewer_name': interview.interviewer.get_full_name(),
                    'date_time': interview.scheduled_at,
                    'location': interview.location_or_link,
                    'notes': interview.notes,
                }

                # 2. Send Email to the CANDIDATE
                cand_html = render_to_string('emails/interview_candidate.html', context)
                cand_text = render_to_string('emails/interview_candidate.txt', context)
                cand_email = EmailMultiAlternatives(
                    subject=f"Interview Invitation: {applicant.job_title.title} at Our Company",
                    body=cand_text,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[applicant.email],
                )
                cand_email.attach_alternative(cand_html, "text/html")
                cand_email.send(fail_silently=False)

                # 3. Send Email to the INTERVIEWER (Internal)
                if interview.interviewer.email:
                    int_html = render_to_string('emails/interview_interviewer.html', context)
                    int_text = render_to_string('emails/interview_interviewer.txt', context)
                    int_email = EmailMultiAlternatives(
                        subject=f"Upcoming Interview: {applicant.name} for {applicant.job_title.title}",
                        body=int_text,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[interview.interviewer.email],
                    )
                    int_email.attach_alternative(int_html, "text/html")
                    int_email.send(fail_silently=False)

                messages.success(request, f"Interview scheduled and emails sent to {applicant.name}!")

            except Exception as e:
                print(f"Error sending interview emails: {str(e)}")
                messages.warning(request, "Interview scheduled, but emails failed to send. Please contact IT.")
            # --- EMAIL LOGIC ENDS HERE ---

            return redirect('applicant-tracking')
    else:
        form = ScheduleInterviewForm()

    context = {
        'form': form,
        'applicant': applicant
    }
    return render(request, 'accounts/schedule_interview.html', context)


@login_required(login_url='login')
def scheduled_interviews(request):
    """Dashboard to see all upcoming scheduled interviews."""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    interviews = Interview.objects.filter(
        status='Scheduled'
    ).select_related('applicant', 'interviewer', 'applicant__job_title').order_by('scheduled_at')

    return render(request, 'accounts/scheduled_interviews.html', {'interviews': interviews})

@login_required(login_url='login')
def update_interview_status(request, interview_id, new_status):
    """Quickly mark an interview as Completed or Cancelled."""
    if request.user.role not in ['hr', 'admin']:
        messages.error(request, 'Access denied.')
        return redirect('job-board')

    interview = get_object_or_404(Interview, id=interview_id)
    
    valid_statuses = ['Scheduled', 'Completed', 'Cancelled']
    if new_status in valid_statuses:
        interview.status = new_status
        interview.save()
        messages.success(request, f"Interview marked as {new_status}.")
    
    return redirect('scheduled_interviews')


@login_required(login_url='login')
def admin_approvals(request):

    if request.user.role != 'admin':
        messages.error(
            request,
            'Access denied.'
        )
        return redirect('employee-dashboard')

    approvals = ApprovalRequest.objects.filter(
        status='PENDING'
    ).order_by('-created_at')

    return render(
        request,
        'accounts/admin_approvals.html',
        {
            'approvals': approvals
        }
    )


@login_required(login_url='login')
def approve_employee_request(request, approval_id):

    if request.user.role != 'admin':
        messages.error(request, 'Access denied.')
        return redirect('employee-dashboard')

    approval = ApprovalRequest.objects.filter(
        id=approval_id,
        status='PENDING',
        action='CREATE',
        model_name='Employee'
    ).first()

    if not approval:
        messages.error(
            request,
            'Approval request not found.'
        )
        return redirect('admin-approvals')

    if request.method == 'POST':

        data = approval.data

        try:

            # --------------------------------
            # 1. CREATE USER
            # --------------------------------
            user = User.objects.create_user(
                username=data['email'],
                email=data['email'],
                password=data['password'],
                first_name=data['first_name'],
                last_name=data['last_name'],
                role=data['role'],
            )

            # --------------------------------
            # 2. SIGNAL CREATES EMPLOYEE
            # --------------------------------
            employee = Employee.objects.get(
                user=user
            )

            # --------------------------------
            # 3. UPDATE EMPLOYEE
            # --------------------------------
            employee.phone_number = data.get('phone')
            employee.department = data.get('department')
            employee.designation = data.get('designation')
            employee.date_of_joining = data.get('join_date')
            employee.date_of_birth = data.get('date_of_birth')
            employee.address = data.get('address')

            # --------------------------------
            # 4. REPORTING MANAGER
            # --------------------------------
            reporting_manager_id = data.get(
                'reporting_manager_id'
            )

            if reporting_manager_id:

                try:
                    reporting_manager = Employee.objects.get(
                        id=reporting_manager_id
                    )

                    employee.reporting_manager = (
                        reporting_manager
                    )

                except Employee.DoesNotExist:
                    pass

            # --------------------------------
            # 5. SAVE EMPLOYEE
            # --------------------------------
            employee.save()

            # --------------------------------
            # 6. UPDATE APPROVAL
            # --------------------------------
            approval.status = 'APPROVED'
            approval.reviewed_by = request.user
            approval.reviewed_at = timezone.now()
            approval.save()

            messages.success(
                request,
                'Employee request approved successfully.'
            )

        except Exception as e:

            messages.error(
                request,
                f'Error approving request: {str(e)}'
            )

    return redirect('admin-approvals')
@login_required(login_url='login')
def reject_employee_request(request, approval_id):

    if request.user.role != 'admin':
        messages.error(
            request,
            'Access denied.'
        )
        return redirect('employee-dashboard')

    approval = ApprovalRequest.objects.filter(
        id=approval_id,
        status='PENDING'
    ).first()

    if not approval:
        messages.error(
            request,
            'Approval request not found.'
        )
        return redirect('admin-approvals')

    if request.method == 'POST':

        approval.status = 'REJECTED'
        approval.reviewed_by = request.user
        approval.reviewed_at = timezone.now()
        approval.save()

        messages.warning(
            request,
            'Employee request rejected.'
        )

    return redirect('admin-approvals')