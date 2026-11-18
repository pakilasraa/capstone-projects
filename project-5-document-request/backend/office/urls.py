from django.urls import path

from office import views

app_name = "office"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("requests/", views.request_list, name="requests"),
    path("requests/<int:pk>/", views.request_detail, name="request_detail"),
    path("catalog/", views.catalog_list, name="catalog"),
    path("people/", views.people, name="people"),
]
