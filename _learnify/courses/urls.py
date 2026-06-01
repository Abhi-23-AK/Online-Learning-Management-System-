from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("admin-access/", views.admin_access, name="admin_access"),
    path("reports/", views.performance_report, name="performance_report"),
    path("courses/<slug:slug>/", views.course_detail, name="course_detail"),
]
