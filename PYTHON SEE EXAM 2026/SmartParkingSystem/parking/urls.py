from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('attendant/', views.attendant_dashboard, name='attendant_dashboard'),
    path('manager/', views.manager_dashboard, name='manager_dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('vehicle-entry/', views.vehicle_entry, name='vehicle_entry'),
    path('vehicle-exit/', views.vehicle_exit, name='vehicle_exit'),
]