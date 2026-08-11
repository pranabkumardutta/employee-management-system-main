from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'accounts'

    def ready(self):
        import os
        # Ensure it only runs in the main process, not the reloader
        if os.environ.get('RUN_MAIN', None) == 'true':
            from . import updater
            updater.start()