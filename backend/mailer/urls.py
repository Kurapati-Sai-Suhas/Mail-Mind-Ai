from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path("sync/",views.sync_emails, name="sync_emails"),
    path("display/", views.display_emails, name="display_emails"),
    path("dashboard/", views.display_emails, name="dashboard"),
    path("filter/<str:category>/", views.display_emails, name="filter_emails"),
]
