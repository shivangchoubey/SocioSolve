from django.urls import path
from . import views

app_name = 'challenges'

urlpatterns = [
    path('', views.challenge_list_view, name='list'),
    path('submit/', views.challenge_submit_view, name='submit'),
    path('my/', views.my_challenges_view, name='my_challenges'),
    path('admin/review/', views.admin_challenge_review_list_view, name='admin_review_list'),
    path('admin/review/<slug:slug>/', views.admin_challenge_review_detail_view, name='admin_review_detail'),
    path('<slug:slug>/', views.challenge_detail_view, name='detail'),
    path('<slug:slug>/edit/', views.challenge_edit_view, name='edit'),
    path('<slug:slug>/delete/', views.challenge_delete_view, name='delete'),
]
