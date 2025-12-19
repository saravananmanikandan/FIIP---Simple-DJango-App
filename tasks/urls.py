from django.urls import path
from . import views

urlpatterns = [
    path("", views.home),  # Single page for everything
]
