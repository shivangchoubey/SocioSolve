from django.urls import path
from . import views

app_name = 'universities'

urlpatterns = [
    # Public Directory & Profile
    path('', views.university_directory_view, name='directory'),
    path('portal/', views.university_dashboard_view, name='dashboard'),
    path('portal/create/', views.university_profile_create_view, name='profile_create'),
    path('portal/edit/', views.university_profile_edit_view, name='profile_edit_self'),
    path('portal/edit/<slug:slug>/', views.university_profile_edit_view, name='profile_edit'),

    # Department Management
    path('portal/departments/', views.department_list_create_view, name='departments'),
    path('portal/departments/<int:pk>/edit/', views.department_edit_view, name='department_edit'),
    path('portal/departments/<int:pk>/delete/', views.department_delete_view, name='department_delete'),

    # Expertise Management
    path('portal/expertise/', views.expertise_list_create_view, name='expertise'),
    path('portal/expertise/<int:pk>/edit/', views.expertise_edit_view, name='expertise_edit'),
    path('portal/expertise/<int:pk>/delete/', views.expertise_delete_view, name='expertise_delete'),

    # Challenge Discovery & Adoption
    path('challenges/', views.university_challenge_discovery_view, name='challenge_discovery'),
    path('challenges/<slug:slug>/adopt/', views.challenge_adopt_view, name='adopt_challenge'),

    # Platform Administrator Review
    path('admin/adoptions/', views.admin_adoption_queue_view, name='admin_adoption_queue'),
    path('admin/adoptions/<int:pk>/', views.admin_adoption_review_view, name='admin_adoption_review'),
    path('admin/verifications/', views.admin_university_verification_queue_view, name='admin_verification_queue'),
    path('admin/verifications/<int:pk>/', views.admin_university_verify_view, name='admin_verify_university'),

    # Detail Station (Slug pattern must be last to prevent collision with static routes)
    path('<slug:slug>/', views.university_detail_view, name='detail'),
]
