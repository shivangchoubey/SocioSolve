from django.urls import path
from . import views

app_name = 'collaboration'

urlpatterns = [
    path('', views.project_list_view, name='project_list'),
    path('launch/<int:adoption_id>/', views.launch_project_from_adoption_view, name='launch_project'),
    path('<slug:slug>/', views.project_detail_view, name='project_detail'),
    path('<slug:slug>/milestones/add/', views.add_milestone_view, name='add_milestone'),
    path('<slug:slug>/milestones/<int:milestone_id>/toggle/', views.toggle_milestone_view, name='toggle_milestone'),
    path('<slug:slug>/updates/add/', views.add_progress_update_view, name='add_progress_update'),
    path('<slug:slug>/status/', views.update_project_status_view, name='update_status'),
    path('<slug:slug>/team/add/', views.add_team_member_view, name='add_team_member'),
    path('<slug:slug>/team/join/', views.request_join_team_view, name='request_join_team'),
    path('<slug:slug>/team/<int:membership_id>/manage/', views.manage_membership_view, name='manage_membership'),
]
