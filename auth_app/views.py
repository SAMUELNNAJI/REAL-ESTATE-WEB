from django import forms
from django.contrib.auth import get_user_model, login
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme


class SignInForm(AuthenticationForm):
    username = forms.CharField(
        label='Email address or username',
        widget=forms.TextInput(
            attrs={'autocomplete': 'username', 'placeholder': 'you@example.com or username'}
        ),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'placeholder': 'Enter your password'}),
    )
    remember_me = forms.BooleanField(required=False, label='Remember me')

    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        if username and password:
            user_model = get_user_model()
            user = user_model._default_manager.filter(username__iexact=username).first()
            if user is None:
                user = user_model._default_manager.filter(email__iexact=username).first()
            if user is not None:
                self.cleaned_data['username'] = user.get_username()
        return super().clean()


class SignUpForm(forms.Form):
    full_name = forms.CharField(max_length=150, label='Full name')
    email = forms.EmailField(label='Email address')
    whatsapp_number = forms.CharField(
        max_length=20,
        label='WhatsApp number',
        required=False,
        widget=forms.TextInput(
            attrs={'autocomplete': 'tel', 'placeholder': 'e.g. +2348012345678'}
        ),
    )
    password1 = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    password2 = forms.CharField(
        label='Confirm password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    terms_accepted = forms.BooleanField(required=True)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        if user_model.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('This email cannot be used for a new account.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            self.add_error('password2', 'Passwords do not match.')
        if password1 and not self.errors.get('password1'):
            try:
                validate_password(password1)
            except ValidationError as error:
                self.add_error('password1', error)
        return cleaned_data

    def save(self):
        from auth_app.models import UserProfile

        full_name = self.cleaned_data['full_name'].strip()
        first_name, _, last_name = full_name.partition(' ')
        email = self.cleaned_data['email']
        user = get_user_model().objects.create_user(
            username=email,
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=self.cleaned_data['password1'],
        )
        whatsapp = self.cleaned_data.get('whatsapp_number', '').strip()
        if whatsapp:
            UserProfile.objects.create(user=user, whatsapp_number=whatsapp)
        return user


class SignInView(LoginView):
    template_name = 'auth_app/signin.html'
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(1209600 if form.cleaned_data['remember_me'] else 86400)
        return response

    def get_default_redirect_url(self):
        if self.request.user.is_staff:
            return reverse('admin:index')
        return reverse('homebuyer:dashboard')


class SignOutView(LogoutView):
    pass


def sign_up(request):
    if request.user.is_authenticated:
        destination = 'admin:index' if request.user.is_staff else 'homebuyer:dashboard'
        return redirect(destination)
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        from app.emails import send_welcome_email
        send_welcome_email(user)
        login(request, user)
        next_url = request.POST.get('next') or request.GET.get('next', '')
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('homebuyer:dashboard')
    return render(request, 'auth_app/signup.html', {'form': form})


class NorvelPasswordResetView(PasswordResetView):
    template_name = 'auth_app/password_reset.html'
    email_template_name = 'auth_app/password_reset_email.html'
    subject_template_name = 'auth_app/password_reset_subject.txt'
    success_url = reverse_lazy('auth_app:password_reset_done')


class NorvelPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'auth_app/password_reset_done.html'


class NorvelPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'auth_app/password_reset_confirm.html'
    success_url = reverse_lazy('auth_app:password_reset_complete')


class NorvelPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'auth_app/password_reset_complete.html'
