from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("organizations/", views.organizations, name="organizations"),
    path("users/", views.users, name="users"),
    path("placements/", views.placements, name="placements"),
    path("placements/<int:pk>/", views.placement_detail, name="placement_detail"),
    path("attendance/", views.attendance_queue, name="attendance_queue"),
    path("attendance/<int:pk>/review/", views.review_attendance, name="review_attendance"),
    path("accomplishments/", views.accomplishments_queue, name="accomplishments_queue"),
    path(
        "accomplishments/<int:pk>/review/",
        views.review_accomplishment,
        name="review_accomplishment",
    ),
    path("reports/", views.reports, name="reports"),
]
