from django.urls import path
from apps.authentication.pages import home
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("", home, name="home"),
    path(
            "accounts/login/",
            auth_views.LoginView.as_view(template_name="roster/login.html", redirect_authenticated_user=True),
            name="login",
        ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
]
