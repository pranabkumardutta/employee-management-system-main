# your_app_name/updater.py
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime

def run_wishes_task():
    print(f"Task started at {datetime.now()}")
    # This calls the logic we previously wrote
    # If you moved the logic to a helper function in views.py, import and call that instead.
    from .views import wishes
    wishes()

def start():
    scheduler = BackgroundScheduler()
    
    # SCHEDULE AT A SPECIFIC TIME
    # hour=9, minute=0 means 9:00 AM every day
    # hour=21, minute=30 would be 9:30 PM
    scheduler.add_job(
        run_wishes_task, 
        'cron', 
        hour=9, 
        minute=30, 
        id='daily_wishes_job',
        replace_existing=True
    )
    
    scheduler.start()