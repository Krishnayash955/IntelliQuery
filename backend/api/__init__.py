# API app
from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    def ready(self):
        # Initialize demo data when Django starts
        from api.utils.db import init_demo_schema, init_mongo_demo
        try:
            init_demo_schema()
            init_mongo_demo()
        except Exception as e:
            print(f"Warning: Could not initialize demo data: {e}")
