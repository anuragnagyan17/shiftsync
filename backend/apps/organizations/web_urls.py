from django.urls import path
from apps.organizations.pages import join
from apps.organizations.pages import organizations

urlpatterns = [
    path("organizations/", organizations, name="organizations"),
    path("join/", join, name="join"),
]
