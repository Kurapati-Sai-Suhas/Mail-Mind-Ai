from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard_redirect, name='root'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path("sync/", views.sync_emails, name="sync_emails"),
    path("display/", views.display_emails, name="display_emails"),
    path("dashboard/", views.display_emails, name="dashboard"),
    path("filter/<str:category>/", views.display_emails, name="filter_emails"),
    path("search/", views.search_emails_view, name="search_emails"),
    path("relabel/<int:email_id>/", views.relabel_email, name="relabel_email"),
]
