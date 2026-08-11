from django.apps import AppConfig


class AttendanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'attendance'

    # ADD THIS FUNCTION:
    def ready(self):
        import attendance.signals  