from django.urls import path

from . import views

app_name = 'homebuyer'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('tour-chat/', views.tour_chat, name='tour_chat'),
    path('tour-chat/<int:pk>/messages/', views.tour_chat_messages, name='tour_chat_messages'),
]
