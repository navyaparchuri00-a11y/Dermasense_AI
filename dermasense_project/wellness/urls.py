from django.urls import path
from . import views

app_name = "wellness"

urlpatterns = [
    path("contact/", views.contact_view, name="contact"),
    path("feedback/", views.feedback_view, name="feedback"),
    path("assistant/ask/", views.assistant_ask_view, name="assistant_ask"),
]
