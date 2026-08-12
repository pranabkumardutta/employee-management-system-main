# Forgot Password Feature - Setup & Usage Guide

## ✅ Implementation Complete!

The forgot password feature has been successfully implemented with the following workflow:

### **Workflow Summary**
1. **Employee/Manager initiates**: Clicks "Forgot Password?" on login page
2. **Request created**: System creates a pending password reset request
3. **HR reviews**: HR/Admin visits "Password Reset Requests" dashboard
4. **HR sends link**: HR clicks "Send Link" for pending request
5. **Email sent**: System sends secure 24-hour expiring reset link via Gmail
6. **User resets**: Employee/Manager clicks link, enters new password
7. **Complete**: Password updated, request marked as completed

---

## 📋 Setup Instructions

### Step 1: Configure Gmail SMTP Settings

You must configure email settings in `EMS/settings.py`. Edit these lines:

```python
EMAIL_HOST_USER = 'your-email@gmail.com'  # Your Gmail address
EMAIL_HOST_PASSWORD = 'your-app-password'  # Gmail App Password (NOT your regular password)
DEFAULT_FROM_EMAIL = 'your-email@gmail.com'  # Same as EMAIL_HOST_USER
```

**How to get Gmail App Password:**
1. Go to https://myaccount.google.com/apppasswords
2. Select "Mail" and "Windows Computer" (or your device)
3. Generate an app password (16 characters)
4. Copy the password and paste it in `EMAIL_HOST_PASSWORD`

**Important:** 
- Gmail requires 2-Factor Authentication enabled
- Use the **App Password** (16 chars), NOT your regular Gmail password
- Keep this password secure in production

### Step 2: Test Email Configuration (Optional)

Run this command to test if Gmail is configured correctly:

```bash
python manage.py shell
```

Then in the Python shell:
```python
from django.core.mail import send_mail
send_mail(
    'Test Email',
    'This is a test email from EMS',
    'your-email@gmail.com',
    ['test@example.com'],
    fail_silently=False,
)
```

---

## 🔐 Features Implemented

### **For Employees/Managers:**
- ✅ "Forgot Password?" link on login page
- ✅ Email-based password reset request
- ✅ Secure 24-hour expiring reset links
- ✅ Password strength validation:
  - Minimum 8 characters
  - At least one uppercase letter
  - At least one number
- ✅ Real-time password strength meter on reset form
- ✅ Eye icon to show/hide passwords
- ✅ Success confirmation after password reset

### **For HR/Admin:**
- ✅ Dashboard: "Password Reset Requests" (Security & Settings menu)
- ✅ View all requests with status badges:
  - 🟡 **Pending** - Waiting for HR to send link
  - 🔵 **Link Sent** - Email sent to user, waiting for reset
  - 🟢 **Completed** - Password successfully reset
  - ⚫ **Expired** - Link expired (24 hours), can resend
- ✅ Statistics: Count of pending/sent/completed/expired requests
- ✅ Search & filter: By email, name, or status
- ✅ Action buttons: Send link, resend expired links
- ✅ Pagination: View 15 requests per page

### **Security Features:**
- ✅ Tokens tied to user password (invalidates if password changes)
- ✅ 24-hour token expiration
- ✅ One-time use (token consumed after reset)
- ✅ Email validation
- ✅ No email enumeration (doesn't reveal if email exists)
- ✅ Password strength requirements
- ✅ CSRF protection on all forms
- ✅ Audit trail (all requests stored in database)

---

## 📧 Email Templates

Two email templates are sent:
1. **Text Email** (`templates/emails/password_reset.txt`) - Plain text fallback
2. **HTML Email** (`templates/emails/password_reset.html`) - Beautiful formatted email

Email includes:
- Welcome message with user's name
- Reset link (valid for 24 hours)
- Security warnings
- Contact info for support
- Professional formatting with gradient header

---

## 🗄️ Database Schema

**PasswordResetRequest Model:**
```
- id (Primary Key)
- user (ForeignKey to User)
- status (pending/sent/completed/expired)
- token (Unique, URL-safe reset token)
- created_at (Request creation timestamp)
- sent_at (When email was sent)
- expires_at (When token expires)
```

Indexes for performance:
- `(user, -created_at)` - Fast lookup by user and date
- `(token)` - Fast token validation

---

## 🛣️ URL Routes

| Route | Purpose | Auth Required |
|-------|---------|---|
| `/accounts/forgot-password/` | Request password reset form | No |
| `/accounts/reset-password/<email>/<token>/` | Reset password form | No (token validates) |
| `/accounts/hr/password-reset-requests/` | HR dashboard | Yes (HR only) |
| `/accounts/hr/send-reset-link/<request_id>/` | Send reset email | Yes (HR only) |

---

## 📝 Views Created

### 1. `forgot_password_request(request)`
- **Type:** Public (no auth required)
- **Method:** GET/POST
- **Purpose:** Employee/Manager enters email to request reset
- **Returns:** Confirmation page or error message

### 2. `password_reset_requests_list(request)` 
- **Type:** Protected (HR only)
- **Method:** GET
- **Purpose:** HR dashboard to view all password reset requests
- **Features:** Search, filter, pagination, statistics

### 3. `hr_send_reset_link(request, request_id)`
- **Type:** Protected (HR only)
- **Method:** GET/POST
- **Purpose:** HR sends reset link via email
- **Generates:** Secure token, sets expiration, sends email

### 4. `reset_password_confirm(request, email, token)`
- **Type:** Public (token validates auth)
- **Method:** GET/POST
- **Purpose:** User resets password with valid token
- **Validates:** Token, expiration, password strength

---

## 🧪 Testing the Feature

### **Test Case 1: Full Workflow**
1. Open login page
2. Click "Forgot Password?"
3. Enter employee email
4. See confirmation: "Check for email..."
5. Go to HR dashboard → "Security & Settings" → "Password Reset Requests"
6. See pending request
7. Click "Send Link"
8. Check email inbox (or console output in debug mode)
9. Click reset link
10. Enter new password (8+ chars, uppercase, number)
11. See success message
12. Login with new password ✅

### **Test Case 2: Token Expiration**
1. Send reset link to employee
2. Wait 24+ hours (or manually set `expires_at` to past time in DB)
3. Click reset link
4. See error: "Link expired"
5. Request new link ✅

### **Test Case 3: Password Validation**
1. Get valid reset link
2. Try password without uppercase → Error ✅
3. Try password without number → Error ✅
4. Try password < 8 chars → Error ✅
5. Try password matching email → Error ✅
6. Enter valid password → Success ✅

---

## 🔧 Configuration Files Modified

| File | Changes |
|------|---------|
| `EMS/settings.py` | Added EMAIL_* settings & PASSWORD_RESET_TIMEOUT |
| `accounts/models.py` | Updated PasswordResetRequest model |
| `accounts/views.py` | Added 4 new views + imports |
| `accounts/urls.py` | Added 4 new URL routes |
| `accounts/email_utils.py` | NEW - Email sending utilities |
| `accounts/token_utils.py` | NEW - Token generation/validation |
| `templates/base.html` | Added HR sidebar link |
| `templates/accounts/login.html` | Added "Forgot Password?" link |
| `templates/accounts/forgot_password.html` | NEW - Request form |
| `templates/accounts/forgot_password_check_email.html` | NEW - Confirmation page |
| `templates/accounts/reset_password.html` | NEW - Password reset form |
| `templates/accounts/hr_reset_requests.html` | NEW - HR dashboard |
| `templates/emails/password_reset.txt` | NEW - Text email template |
| `templates/emails/password_reset.html` | NEW - HTML email template |

---

## 📦 Dependencies

All dependencies are already included in Django:
- `django.contrib.auth.tokens` - PasswordResetTokenGenerator
- `django.core.mail` - EmailMessage, send_mail
- `django.utils.http` - urlsafe_base64_encode/decode
- `django.contrib.auth.password_validation` - Password validators

**No additional packages needed!**

---

## 🧾 Git Ignore File

A `.gitignore` file tells Git which files or folders should not be tracked in the repository. It is useful for keeping your project clean and avoiding unnecessary files such as cache folders, virtual environments, local settings, and uploaded media.

Example `.gitignore` content for this Django project:

```gitignore
__pycache__/
*.py[cod]
*.log
venv/
.env
.db.sqlite3
media/
```

This helps prevent temporary files and local environment data from being pushed to GitHub.

---

## 🚀 Debug Mode Email

For development without Gmail:

In `EMS/settings.py`, temporary use console backend:
```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
```

This prints emails to console instead of sending them.

---

## 🐛 Troubleshooting

### **Email not sending?**
1. Check EMAIL_HOST_USER and EMAIL_HOST_PASSWORD in settings.py
2. Verify Gmail App Password (not regular password)
3. Confirm 2FA is enabled on Gmail account
4. Check ALLOWED_HOSTS includes your domain
5. Try console backend first to debug

### **Token invalid error?**
1. Token is tied to user password - if they change password, old tokens invalid
2. Token expires after 24 hours
3. Each token can only be used once
4. Check expires_at timestamp in database

### **Can't access HR dashboard?**
1. Make sure logged in as HR role
2. Check if user.role == 'hr' in database
3. Verify HR has employee profile created

---

## 📊 Database Queries

Check pending requests:
```python
from accounts.models import PasswordResetRequest
pending = PasswordResetRequest.objects.filter(status='pending')
```

Check expired requests:
```python
from django.utils import timezone
expired = PasswordResetRequest.objects.filter(expires_at__lt=timezone.now())
```

---

## 🎯 Production Checklist

- [ ] Set `DEBUG = False` in settings.py
- [ ] Configure real Gmail account with App Password
- [ ] Set `ALLOWED_HOSTS` correctly
- [ ] Use environment variables for email credentials (not hardcoded)
- [ ] Enable HTTPS (required for cookies)
- [ ] Test email sending
- [ ] Backup database with PasswordResetRequest table
- [ ] Monitor for failed login attempts
- [ ] Set up email rate limiting (optional)
- [ ] Archive old completed requests (optional)

---

**Implementation completed successfully!** 🎉
All templates are styled consistently with your existing UI.
