from django.urls import path
from . import views

app_name = 'partnerships'

urlpatterns = [
    path('', views.partner_directory_view, name='directory'),
    path('portal/', views.industry_dashboard_view, name='dashboard'),
    path('portal/setup/', views.industry_profile_setup_view, name='profile_setup'),
    path('portal/request/', views.partnership_request_create_view, name='request_create'),
    path('admin/queue/', views.admin_partner_queue_view, name='admin_queue'),
    path('admin/verify/<int:pk>/', views.admin_verify_industry_view, name='admin_verify_industry'),
    path('admin/review/<int:pk>/', views.admin_review_partnership_view, name='admin_review_request'),
]
