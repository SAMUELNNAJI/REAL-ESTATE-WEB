from django.urls import path

from . import views

app_name = 'homebuyer'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('saved-homes/', views.saved_properties, name='saved_properties'),
    path('saved-homes/<int:pk>/', views.toggle_saved_property, name='toggle_saved_property'),
    path('tour-chat/', views.tour_chat, name='tour_chat'),
    path('tour-chat/<int:pk>/messages/', views.tour_chat_messages, name='tour_chat_messages'),
]
