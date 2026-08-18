from django.urls import path
from . import views
from accounts import views as account_views

urlpatterns = [
    # Employee Queries
    path('submit/', views.submit_query, name='submit-query'),
    path('status/', views.query_status, name='query-status'),
    
    # Manager Query Management
    path('team/', views.view_team_queries, name='view-team-queries'),
    path('<int:query_id>/respond/', views.respond_to_query, name='respond-to-query'),
    
    # HR Query Management
    path('manage/', views.manage_queries, name='manage-queries'),
    path('<int:query_id>/hr-respond/', views.hr_respond_query, name='hr-respond-query'),
    path('<int:query_id>/details/', views.respond_to_query, name='query-detail'),
]