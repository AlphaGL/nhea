# events/urls.py
from django.urls import path
from . import views
from . import admin_views

urlpatterns = [
    # Public URLs
    path('', views.home_view, name='home'),
    path('dashboard/', views.public_dashboard_view, name='public_dashboard'),
    path('event/<slug:slug>/', views.event_detail_view, name='event_detail'),
    path('event/<slug:slug>/vote/', views.voting_view, name='voting'),
    path('event/<slug:slug>/nominate/', views.submit_nomination_view, name='submit_nomination'),
    path('event/<slug:slug>/rsvp/', views.rsvp_view, name='rsvp'),
    
    # Admin URLs
    path('admin/dashboard/', admin_views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/event/create/', admin_views.manage_event_view, name='manage_event'),
    path('admin/event/<slug:slug>/', admin_views.admin_event_detail_view, name='admin_event_detail'),
    path('admin/event/<slug:slug>/edit/', admin_views.manage_event_view, name='edit_event'),
    path('admin/event/<slug:slug>/categories/', admin_views.manage_categories_view, name='manage_categories'),
    path('admin/event/<slug:slug>/nominations/', admin_views.manage_nominations_view, name='manage_nominations'),
    path('admin/event/<slug:slug>/analytics/', admin_views.analytics_view, name='analytics'),
    path('admin/event/<slug:slug>/reveal-winners/', admin_views.reveal_winners_view, name='reveal_winners'),
    path('admin/event/<slug:slug>/export-votes/', admin_views.export_votes_view, name='export_votes'),
    path('admin/nomination/<int:nomination_id>/approve/', admin_views.approve_nomination_view, name='approve_nomination'),
    path('admin/nomination/<int:nomination_id>/reject/', admin_views.reject_nomination_view, name='reject_nomination'),
    path('admin/audit-logs/', admin_views.audit_logs_view, name='audit_logs'),
]
