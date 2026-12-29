from django.urls import path

from . import admin_dashboard

app_name = 'admin'

urlpatterns = [
    path('', admin_dashboard.dashboard, name='index'),
    path('properties/', admin_dashboard.property_list, name='property_list'),
    path('properties/add/', admin_dashboard.property_create, name='property_create'),
    path('properties/export/', admin_dashboard.export_properties, name='property_export'),
    path('properties/<int:pk>/edit/', admin_dashboard.property_update, name='property_update'),
    path('properties/<int:pk>/delete/', admin_dashboard.property_delete, name='property_delete'),
    path('homebuyers/', admin_dashboard.homebuyer_list, name='homebuyer_list'),
    path('homebuyers/add/', admin_dashboard.homebuyer_create, name='homebuyer_create'),
    path('homebuyers/<int:pk>/edit/', admin_dashboard.homebuyer_update, name='homebuyer_update'),
    path('homebuyers/<int:pk>/status/', admin_dashboard.homebuyer_toggle, name='homebuyer_toggle'),
    path('chats/', admin_dashboard.chat_list, name='chat_list'),
    path('chats/<int:pk>/', admin_dashboard.chat_detail, name='chat_detail'),
    path('chats/<int:pk>/messages/', admin_dashboard.chat_messages, name='chat_messages'),
    path('blogs/', admin_dashboard.blog_list, name='blog_list'),
    path('blogs/add/', admin_dashboard.blog_create, name='blog_create'),
    path('blogs/<int:pk>/edit/', admin_dashboard.blog_update, name='blog_update'),
    path('blogs/<int:pk>/delete/', admin_dashboard.blog_delete, name='blog_delete'),
    path('videos/', admin_dashboard.video_list, name='video_list'),
    path('videos/add/', admin_dashboard.video_create, name='video_create'),
    path('videos/<int:pk>/edit/', admin_dashboard.video_update, name='video_update'),
    path('videos/<int:pk>/delete/', admin_dashboard.video_delete, name='video_delete'),
    path('team/', admin_dashboard.team_list, name='team_list'),
    path('team/add/', admin_dashboard.team_create, name='team_create'),
    path('team/<int:pk>/edit/', admin_dashboard.team_update, name='team_update'),
    path('team/<int:pk>/status/', admin_dashboard.team_toggle, name='team_toggle'),
    path('groups/', admin_dashboard.group_list, name='group_list'),
    path('groups/add/', admin_dashboard.group_create, name='group_create'),
    path('groups/<int:pk>/edit/', admin_dashboard.group_update, name='group_update'),
    path('groups/<int:pk>/delete/', admin_dashboard.group_delete, name='group_delete'),
    path('settings/password/', admin_dashboard.DashboardPasswordChangeView.as_view(), name='password_change'),
]
