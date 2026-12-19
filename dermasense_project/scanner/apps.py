import os
import sys
import threading
from django.apps import AppConfig


class ScannerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "scanner"

    def ready(self):
        is_runserver = "runserver" in sys.argv
        is_worker = os.environ.get("RUN_MAIN") == "true" or "--noreload" in sys.argv
        if is_runserver and is_worker:
            def _preload():
                try:
                    from .services.model_loader import load_model_and_metadata
                    load_model_and_metadata()
                except Exception:
                    pass

            threading.Thread(target=_preload, daemon=True).start()
