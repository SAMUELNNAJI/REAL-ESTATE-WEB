from django.urls import path

from .views import (
    NorvelPasswordResetCompleteView,
    NorvelPasswordResetConfirmView,
    NorvelPasswordResetDoneView,
    NorvelPasswordResetView,
    SignInView,
    SignOutView,
    sign_up,
)

app_name = 'auth_app'

urlpatterns = [
    path('signin/', SignInView.as_view(), name='signin'),
    path('signup/', sign_up, name='signup'),
    path('logout/', SignOutView.as_view(), name='logout'),
    path('password-reset/', NorvelPasswordResetView.as_view(), name='password_reset'),
    path(
        'password-reset/done/',
        NorvelPasswordResetDoneView.as_view(),
        name='password_reset_done',
    ),
    path(
        'password-reset/confirm/<uidb64>/<token>/',
        NorvelPasswordResetConfirmView.as_view(),
        name='password_reset_confirm',
    ),
    path(
        'password-reset/complete/',
        NorvelPasswordResetCompleteView.as_view(),
        name='password_reset_complete',
    ),
]
