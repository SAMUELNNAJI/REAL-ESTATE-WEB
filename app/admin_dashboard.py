from datetime import date
from decimal import Decimal
from functools import wraps
import csv
from pathlib import Path

from django import forms
from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.password_validation import validate_password
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.contrib import messages
from django.contrib.auth.views import PasswordChangeView

from app.emails import (
    notify_subscribers_new_blog,
    notify_subscribers_new_property,
    send_buyer_chat_reminder_email,
    send_team_credentials_email,
    send_team_permissions_email,
)
from homebuyer.models import BlogPost, Property, PropertyVideo, TourChatMessage, TourChatThread
from homebuyer.views import (
    classify_attachment,
    extract_message_input,
    serialize_chat_message,
)


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = (
            'title', 'address', 'location', 'property_type', 'listing_type',
            'status', 'price', 'bedrooms', 'bathrooms', 'area_sqm',
            'image', 'description', 'featured', 'in_estate',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = (
            'title', 'category', 'read_time_minutes', 'author_name',
            'cover_image', 'excerpt', 'content', 'featured', 'published',
        )
        widgets = {
            'excerpt': forms.Textarea(attrs={'rows': 3}),
            'content': forms.Textarea(attrs={'rows': 8}),
        }


class PropertyVideoForm(forms.ModelForm):
    class Meta:
        model = PropertyVideo
        fields = (
            'title', 'location', 'property_ref', 'video', 'video_url',
            'poster', 'poster_url', 'caption', 'order', 'published',
        )
        widgets = {
            'caption': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {
            'property_ref': 'Linked property (optional)',
            'video': 'Upload video file (MP4/WebM)',
            'video_url': 'Or external video URL',
            'poster': 'Thumbnail image (optional)',
            'poster_url': 'Or thumbnail URL (optional)',
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('video') and not cleaned.get('video_url'):
            raise forms.ValidationError('Upload a video file or provide a video URL.')
        return cleaned


class DashboardUserForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        label='Temporary password',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='Leave blank when editing to keep the current password.',
    )
    groups = forms.ModelMultipleChoiceField(
        queryset=Group.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Access groups',
    )

    class Meta:
        model = get_user_model()
        fields = ('username', 'email', 'first_name', 'last_name', 'is_active', 'groups')

    def __init__(self, *args, **kwargs):
        manage_groups = kwargs.pop('manage_groups', False)
        super().__init__(*args, **kwargs)
        if manage_groups:
            self.fields['groups'].queryset = Group.objects.order_by('name')
        else:
            self.fields.pop('groups')
        self.fields['password'].required = self.instance.pk is None

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password:
            validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        elif not user.pk:
            user.set_unusable_password()
        if commit:
            user.save()
        return user


class AccessGroupForm(forms.ModelForm):
    members = forms.ModelMultipleChoiceField(
        queryset=get_user_model().objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Team members',
        help_text='Select which team members belong to this group.',
    )

    class Meta:
        model = Group
        fields = ('name', 'permissions')
        widgets = {'permissions': forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.fields['permissions'].queryset = (
            Permission.objects.filter(
                content_type__model__in=('property', 'blogpost', 'propertyvideo', 'tourchatthread', 'user')
            )
            .select_related('content_type')
            .order_by('content_type__model', 'codename')
        )
        # Only staff non-superuser accounts can be assigned to groups
        self.fields['members'].queryset = (
            User.objects.filter(is_staff=True, is_superuser=False)
            .order_by('first_name', 'last_name', 'username')
        )
        # Pre-populate members if editing an existing group
        if self.instance.pk:
            self.fields['members'].initial = (
                User.objects.filter(groups=self.instance, is_staff=True, is_superuser=False)
            )

    def save(self, commit=True):
        group = super().save(commit=commit)
        if commit:
            # Sync group membership: add/remove users as needed
            new_members = set(self.cleaned_data.get('members', []))
            current_members = set(
                get_user_model().objects.filter(
                    groups=group, is_staff=True, is_superuser=False
                )
            )
            for user in new_members - current_members:
                user.groups.add(group)
            for user in current_members - new_members:
                user.groups.remove(group)
        return group


class DashboardPasswordChangeView(PasswordChangeView):
    template_name = 'admin/password_change.html'
    form_class = PasswordChangeForm
    success_url = reverse_lazy('admin:index')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Your password has been updated.')
        return response


def _superuser_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('auth_app:signin')}?next={request.path}")
        if not request.user.is_active or not request.user.is_staff or not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


def _perm_required(*perms):
    """Allow superusers or staff members holding at least one listed permission."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"{reverse('auth_app:signin')}?next={request.path}")
            if not request.user.is_active or not request.user.is_staff:
                raise PermissionDenied
            if request.user.is_superuser or any(request.user.has_perm(p) for p in perms):
                return view(request, *args, **kwargs)
            raise PermissionDenied
        return wrapped
    return decorator


def _log_admin_action(request, obj, action, message):
    LogEntry.objects.create(
        user=request.user,
        content_type=ContentType.objects.get_for_model(obj),
        object_id=str(obj.pk),
        object_repr=str(obj)[:200],
        action_flag=action,
        change_message=message,
    )


def _monthly_listing_activity(today, months=12):
    results = []
    current_month_index = today.year * 12 + today.month - 1
    for offset in reversed(range(months)):
        year, zero_based_month = divmod(current_month_index - offset, 12)
        month = zero_based_month + 1
        start = date(year, month, 1)
        end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
        count = Property.objects.filter(
            created_at__date__gte=start,
            created_at__date__lt=end,
        ).count()
        results.append({'label': start.strftime('%b'), 'count': count})
    return results


def _page(request, queryset, per_page=25):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


@staff_member_required(login_url='auth_app:signin')
def dashboard(request):
    user = request.user
    if not user.is_superuser and not user.has_perm('homebuyer.view_property'):
        if any(user.has_perm(p) for p in ('homebuyer.view_blogpost', 'homebuyer.add_blogpost', 'homebuyer.change_blogpost', 'homebuyer.delete_blogpost')):
            return redirect('admin:blog_list')
        if any(user.has_perm(p) for p in ('homebuyer.add_property', 'homebuyer.change_property', 'homebuyer.delete_property')):
            return redirect('admin:property_list')
        if any(user.has_perm(p) for p in ('homebuyer.view_tourchatthread', 'homebuyer.change_tourchatthread')):
            return redirect('admin:chat_list')
        if any(user.has_perm(p) for p in ('auth.view_user', 'auth.add_user', 'auth.change_user')):
            return redirect('admin:homebuyer_list')
        raise PermissionDenied

    user_model = get_user_model()
    property_count = Property.objects.count()
    available_count = Property.objects.filter(status=Property.Status.AVAILABLE).count()
    customer_count = user_model.objects.filter(is_staff=False, is_superuser=False).count()
    agent_count = user_model.objects.filter(is_staff=True, is_superuser=False).count()
    inventory_value = (
        Property.objects.filter(status=Property.Status.AVAILABLE).aggregate(total=Sum('price'))['total']
        or Decimal('0')
    )
    today = timezone.localdate()
    context = {
        'page_title': 'Overview',
        'active_nav': 'overview',
        'metrics': [
            {'label': 'Total properties', 'value': f'{property_count:,}', 'note': f'{available_count:,} currently available', 'icon': 'property', 'color': 'orange', 'url': reverse('admin:property_list')},
            {'label': 'Homebuyers', 'value': f'{customer_count:,}', 'note': 'Registered customer accounts', 'icon': 'customers', 'color': 'green', 'url': reverse('admin:homebuyer_list')},
            {'label': 'Team members', 'value': f'{agent_count:,}', 'note': 'Staff accounts excluding superusers', 'icon': 'agents', 'color': 'blue', 'url': reverse('admin:team_list')},
            {'label': 'Available inventory', 'value': f'₦{inventory_value:,.0f}', 'note': 'Combined price of available listings', 'icon': 'value', 'color': 'violet', 'url': f"{reverse('admin:property_list')}?status=available"},
        ],
        'monthly_listing_activity': _monthly_listing_activity(today),
        'recent_properties': Property.objects.all()[:8],
        'recent_activity': LogEntry.objects.select_related('user', 'content_type').order_by('-action_time')[:6],
        'available_count': available_count,
        'draft_count': Property.objects.filter(status=Property.Status.DRAFT).count(),
        'under_offer_count': Property.objects.filter(status=Property.Status.UNDER_OFFER).count(),
        'sold_count': Property.objects.filter(status=Property.Status.SOLD).count(),
        'rented_count': Property.objects.filter(status=Property.Status.RENTED).count(),
        'today': today,
    }
    return render(request, 'admin/index.html', context)


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_property', 'homebuyer.add_property', 'homebuyer.change_property', 'homebuyer.delete_property')
def property_list(request):
    properties = Property.objects.all()
    status = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()
    valid_statuses = {value for value, _ in Property.Status.choices}
    if status in valid_statuses:
        properties = properties.filter(status=status)
    if search:
        properties = properties.filter(
            Q(title__icontains=search) | Q(location__icontains=search) |
            Q(address__icontains=search)
        )
    return render(request, 'admin/property_list.html', {
        'page_title': 'Properties',
        'active_nav': 'properties',
        'properties': _page(request, properties),
        'status_filter': status,
        'search_query': search,
        'status_choices': Property.Status.choices,
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.add_property')
def property_create(request):
    form = PropertyForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        property_obj = form.save()
        _log_admin_action(request, property_obj, ADDITION, 'Created property from dashboard.')
        if property_obj.status == Property.Status.AVAILABLE:
            notify_subscribers_new_property(property_obj)
        messages.success(request, f'{property_obj.title} has been added.')
        return redirect('admin:property_list')
    return render(request, 'admin/property_form.html', {
        'page_title': 'Add a property',
        'active_nav': 'properties',
        'form': form,
        'submit_label': 'Publish property',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.change_property')
def property_update(request, pk):
    property_obj = get_object_or_404(Property, pk=pk)
    form = PropertyForm(request.POST or None, request.FILES or None, instance=property_obj)
    if request.method == 'POST' and form.is_valid():
        property_obj = form.save()
        _log_admin_action(request, property_obj, CHANGE, 'Updated property from dashboard.')
        messages.success(request, f'{property_obj.title} has been updated.')
        return redirect('admin:property_list')
    return render(request, 'admin/property_form.html', {
        'page_title': 'Edit property',
        'active_nav': 'properties',
        'form': form,
        'property_obj': property_obj,
        'submit_label': 'Save changes',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.delete_property')
def property_delete(request, pk):
    property_obj = get_object_or_404(Property, pk=pk)
    if request.method == 'POST':
        title = property_obj.title
        _log_admin_action(request, property_obj, DELETION, 'Deleted property from dashboard.')
        property_obj.delete()
        messages.success(request, f'{title} has been removed.')
        return redirect('admin:property_list')
    return render(request, 'admin/confirm_delete.html', {
        'page_title': 'Remove property',
        'active_nav': 'properties',
        'object_label': 'property',
        'object_name': property_obj.title,
        'cancel_url': reverse('admin:property_list'),
    })


def _user_queryset(kind):
    user_model = get_user_model()
    if kind == 'team':
        return user_model.objects.filter(is_staff=True, is_superuser=False)
    return user_model.objects.filter(is_staff=False, is_superuser=False)


@staff_member_required(login_url='auth_app:signin')
@_perm_required('auth.view_user', 'auth.add_user', 'auth.change_user')
def homebuyer_list(request):
    return _user_list(request, 'buyers')


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def team_list(request):
    return _user_list(request, 'team')


def _user_list(request, kind):
    users = _user_queryset(kind).select_related('norvel_profile')
    search = request.GET.get('q', '').strip()
    if search:
        users = users.filter(
            Q(username__icontains=search) | Q(email__icontains=search) |
            Q(first_name__icontains=search) | Q(last_name__icontains=search)
        )
    is_team = kind == 'team'
    return render(request, 'admin/user_list.html', {
        'page_title': 'Team members' if is_team else 'Homebuyers',
        'active_nav': 'team' if is_team else 'homebuyers',
        'users': _page(request, users),
        'search_query': search,
        'is_team': is_team,
        'add_url': reverse('admin:team_create' if is_team else 'admin:homebuyer_create'),
        'edit_route': 'admin:team_update' if is_team else 'admin:homebuyer_update',
        'status_route': 'admin:team_toggle' if is_team else 'admin:homebuyer_toggle',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('auth.add_user')
def homebuyer_create(request):
    return _user_form(request, 'buyers')


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def team_create(request):
    return _user_form(request, 'team')


def _user_form(request, kind, user=None):
    is_team = kind == 'team'
    previous_group_ids = set(user.groups.values_list('pk', flat=True)) if (user and is_team) else set()
    form = DashboardUserForm(request.POST or None, instance=user, manage_groups=is_team)
    if request.method == 'POST' and form.is_valid():
        account = form.save(commit=False)
        account.is_staff = is_team
        account.is_superuser = False
        account.save()
        form.save_m2m()
        _log_admin_action(
            request, account, CHANGE if user else ADDITION,
            'Updated account from dashboard.' if user else 'Created account from dashboard.',
        )
        if is_team:
            current_groups = list(account.groups.prefetch_related('permissions').all())
            raw_password = form.cleaned_data.get('password')
            if user is None and raw_password:
                send_team_credentials_email(account, raw_password, current_groups, request=request)
            elif user is not None and set(g.pk for g in current_groups) != previous_group_ids:
                send_team_permissions_email(account, current_groups)
        messages.success(request, f'{account.get_full_name() or account.username} has been saved.')
        return redirect('admin:team_list' if is_team else 'admin:homebuyer_list')
    return render(request, 'admin/user_form.html', {
        'page_title': ('Edit' if user else 'Add') + (' team member' if is_team else ' homebuyer'),
        'active_nav': 'team' if is_team else 'homebuyers',
        'form': form,
        'is_team': is_team,
        'submit_label': 'Save changes' if user else 'Create account',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('auth.change_user')
def homebuyer_update(request, pk):
    user = get_object_or_404(_user_queryset('buyers'), pk=pk)
    return _user_form(request, 'buyers', user)


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def team_update(request, pk):
    user = get_object_or_404(_user_queryset('team'), pk=pk)
    return _user_form(request, 'team', user)


@require_POST
@staff_member_required(login_url='auth_app:signin')
@_perm_required('auth.change_user')
def homebuyer_toggle(request, pk):
    return _toggle_account(request, pk, 'buyers')


@require_POST
@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def team_toggle(request, pk):
    return _toggle_account(request, pk, 'team')


def _toggle_account(request, pk, kind):
    account = get_object_or_404(_user_queryset(kind), pk=pk)
    account.is_active = not account.is_active
    account.save(update_fields=['is_active'])
    _log_admin_action(request, account, CHANGE, 'Activated account.' if account.is_active else 'Deactivated account.')
    messages.success(request, f'{account.username} is now {"active" if account.is_active else "inactive"}.')
    return redirect('admin:team_list' if kind == 'team' else 'admin:homebuyer_list')


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def group_list(request):
    User = get_user_model()
    groups = (
        Group.objects.annotate(member_count=Count('user'))
        .prefetch_related('permissions', 'user_set')
        .order_by('name')
    )
    # Attach only staff members to each group for display
    for group in groups:
        group.staff_members = [
            u for u in group.user_set.all()
            if u.is_staff and not u.is_superuser
        ]
    return render(request, 'admin/group_list.html', {
        'page_title': 'Access groups',
        'active_nav': 'groups',
        'groups': groups,
    })


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def group_create(request):
    return _group_form(request)


@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def group_update(request, pk):
    return _group_form(request, get_object_or_404(Group, pk=pk))


def _group_form(request, group=None):
    is_new = group is None
    form = AccessGroupForm(request.POST or None, instance=group)
    if request.method == 'POST' and form.is_valid():
        group = form.save()
        _log_admin_action(request, group, ADDITION if is_new else CHANGE, 'Saved access group from dashboard.')
        if not is_new:
            for member in group.user_set.filter(is_active=True, is_staff=True).prefetch_related('groups__permissions'):
                send_team_permissions_email(member, list(member.groups.all()))
        messages.success(request, f'The “{group.name}” group has been saved.')
        return redirect('admin:group_list')
    return render(request, 'admin/group_form.html', {
        'page_title': 'Edit access group' if group else 'Create access group',
        'active_nav': 'groups',
        'form': form,
        'submit_label': 'Save group' if group else 'Create group',
    })


@require_POST
@staff_member_required(login_url='auth_app:signin')
@_superuser_required
def group_delete(request, pk):
    group = get_object_or_404(Group, pk=pk)
    name = group.name
    _log_admin_action(request, group, DELETION, 'Deleted access group from dashboard.')
    group.delete()
    messages.success(request, f'The “{name}” group has been removed.')
    return redirect('admin:group_list')


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_property', 'homebuyer.add_property', 'homebuyer.change_property', 'homebuyer.delete_property')
def export_properties(request):
    properties = Property.objects.all()
    status = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()
    valid_statuses = {value for value, _ in Property.Status.choices}
    if status in valid_statuses:
        properties = properties.filter(status=status)
    if search:
        properties = properties.filter(
            Q(title__icontains=search) | Q(location__icontains=search) |
            Q(address__icontains=search)
        )
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="norvel-properties.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Property', 'Address', 'Location', 'Type', 'Listing', 'Price', 'Status'])
    for item in properties:
        writer.writerow([item.title, item.address, item.location, item.get_property_type_display(),
                         item.get_listing_type_display(), item.price, item.get_status_display()])
    return response


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_tourchatthread', 'homebuyer.change_tourchatthread')
def chat_list(request):
    search = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    threads = TourChatThread.objects.select_related('homebuyer', 'property_ref').annotate(
        unread_count=Count(
            'messages',
            filter=Q(messages__is_admin_reply=False, messages__is_read=False),
        )
    ).prefetch_related('messages')
    if search:
        threads = threads.filter(
            Q(property_title__icontains=search)
            | Q(property_location__icontains=search)
            | Q(homebuyer__username__icontains=search)
            | Q(homebuyer__email__icontains=search)
            | Q(homebuyer__first_name__icontains=search)
            | Q(homebuyer__last_name__icontains=search)
        )
    valid_statuses = {value for value, _ in TourChatThread.Status.choices}
    if status in valid_statuses:
        threads = threads.filter(status=status)

    thread_items = list(threads)
    for thread in thread_items:
        msgs = list(thread.messages.all())
        thread.last_message = msgs[-1] if msgs else None

    return render(request, 'admin/chat_list.html', {
        'page_title': 'Tour chats',
        'active_nav': 'chats',
        'threads': thread_items,
        'search_query': search,
        'status_filter': status,
        'status_choices': TourChatThread.Status.choices,
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_tourchatthread', 'homebuyer.change_tourchatthread')
def chat_detail(request, pk):
    thread = get_object_or_404(
        TourChatThread.objects.select_related('homebuyer', 'homebuyer__norvel_profile', 'property_ref'),
        pk=pk,
    )
    if thread.property_ref is None and thread.property_title:
        matched = Property.objects.filter(title__iexact=thread.property_title).first()
        if matched:
            thread.property_ref = matched
            thread.save(update_fields=['property_ref'])
    thread.messages.filter(is_admin_reply=False, is_read=False).update(is_read=True)

    if request.method == 'POST':
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        new_status = request.POST.get('status')
        if new_status in {value for value, _ in TourChatThread.Status.choices}:
            thread.status = new_status
            thread.save(update_fields=['status', 'updated_at'])
            messages.success(request, f'Tour chat marked as {thread.get_status_display()}.')
            return redirect('admin:chat_detail', pk=thread.pk)

        body, uploaded_file = extract_message_input(request)
        kind, file_error = classify_attachment(uploaded_file)

        if file_error:
            if is_ajax:
                return JsonResponse({'ok': False, 'error': file_error}, status=400)
            messages.error(request, file_error)
            return redirect('admin:chat_detail', pk=thread.pk)

        if body or uploaded_file:
            msg = TourChatMessage.objects.create(
                thread=thread,
                sender=request.user,
                is_admin_reply=True,
                body=body,
                attachment=uploaded_file,
                attachment_name=Path(uploaded_file.name).name[:255] if uploaded_file else '',
                attachment_kind=kind,
            )
            thread.save(update_fields=['updated_at'])
            send_buyer_chat_reminder_email(thread, body, request=request)
            if is_ajax:
                return JsonResponse({'ok': True, 'message': serialize_chat_message(msg, thread.homebuyer)})
        elif is_ajax:
            return JsonResponse({'ok': False, 'error': 'Please enter a reply or attach a file.'}, status=400)

        return redirect('admin:chat_detail', pk=thread.pk)

    return render(request, 'admin/chat_detail.html', {
        'page_title': f'Chat: {thread.property_title}',
        'active_nav': 'chats',
        'thread': thread,
        'chat_messages': thread.messages.select_related('sender'),
        'status_choices': TourChatThread.Status.choices,
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_tourchatthread', 'homebuyer.change_tourchatthread')
@require_GET
def chat_messages(request, pk):
    thread = get_object_or_404(TourChatThread, pk=pk)
    thread.messages.filter(is_admin_reply=False, is_read=False).update(is_read=True)
    data = [
        serialize_chat_message(m, thread.homebuyer)
        for m in thread.messages.select_related('sender')
    ]
    return JsonResponse({'messages': data, 'status': thread.get_status_display()})


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_blogpost', 'homebuyer.add_blogpost', 'homebuyer.change_blogpost', 'homebuyer.delete_blogpost')
def blog_list(request):
    posts = BlogPost.objects.all()
    search = request.GET.get('q', '').strip()
    if search:
        posts = posts.filter(
            Q(title__icontains=search) | Q(category__icontains=search) | Q(excerpt__icontains=search)
        )
    return render(request, 'admin/blog_list.html', {
        'page_title': 'Blogs',
        'active_nav': 'blogs',
        'posts': _page(request, posts),
        'search_query': search,
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.add_blogpost')
def blog_create(request):
    form = BlogPostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save()
        _log_admin_action(request, post, ADDITION, 'Created blog post from dashboard.')
        if post.published:
            notify_subscribers_new_blog(post)
        messages.success(request, f'"{post.title}" has been published.')
        return redirect('admin:blog_list')
    return render(request, 'admin/blog_form.html', {
        'page_title': 'Write a blog post',
        'active_nav': 'blogs',
        'form': form,
        'submit_label': 'Publish blog post',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.change_blogpost')
def blog_update(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    form = BlogPostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == 'POST' and form.is_valid():
        post = form.save()
        _log_admin_action(request, post, CHANGE, 'Updated blog post from dashboard.')
        messages.success(request, f'"{post.title}" has been updated.')
        return redirect('admin:blog_list')
    return render(request, 'admin/blog_form.html', {
        'page_title': 'Edit blog post',
        'active_nav': 'blogs',
        'form': form,
        'blog_post': post,
        'submit_label': 'Save changes',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.delete_blogpost')
def blog_delete(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    if request.method == 'POST':
        title = post.title
        _log_admin_action(request, post, DELETION, 'Deleted blog post from dashboard.')
        post.delete()
        messages.success(request, f'"{title}" has been removed.')
        return redirect('admin:blog_list')
    return render(request, 'admin/confirm_delete.html', {
        'page_title': 'Remove blog post',
        'active_nav': 'blogs',
        'object_name': post.title,
        'object_kind': 'blog post',
        'cancel_url': reverse('admin:blog_list'),
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.view_propertyvideo', 'homebuyer.add_propertyvideo', 'homebuyer.change_propertyvideo', 'homebuyer.delete_propertyvideo')
def video_list(request):
    videos = PropertyVideo.objects.select_related('property_ref').all()
    search = request.GET.get('q', '').strip()
    if search:
        videos = videos.filter(
            Q(title__icontains=search) | Q(location__icontains=search) | Q(caption__icontains=search)
        )
    return render(request, 'admin/video_list.html', {
        'page_title': 'Video displays',
        'active_nav': 'videos',
        'videos': _page(request, videos),
        'search_query': search,
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.add_propertyvideo')
def video_create(request):
    form = PropertyVideoForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        video_obj = form.save()
        _log_admin_action(request, video_obj, ADDITION, 'Added property video from dashboard.')
        messages.success(request, f'"{video_obj.title}" has been uploaded.')
        return redirect('admin:video_list')
    return render(request, 'admin/video_form.html', {
        'page_title': 'Add house video',
        'active_nav': 'videos',
        'form': form,
        'submit_label': 'Publish video',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.change_propertyvideo')
def video_update(request, pk):
    video_obj = get_object_or_404(PropertyVideo, pk=pk)
    form = PropertyVideoForm(request.POST or None, request.FILES or None, instance=video_obj)
    if request.method == 'POST' and form.is_valid():
        video_obj = form.save()
        _log_admin_action(request, video_obj, CHANGE, 'Updated property video from dashboard.')
        messages.success(request, f'"{video_obj.title}" has been updated.')
        return redirect('admin:video_list')
    return render(request, 'admin/video_form.html', {
        'page_title': 'Edit house video',
        'active_nav': 'videos',
        'form': form,
        'video_obj': video_obj,
        'submit_label': 'Save changes',
    })


@staff_member_required(login_url='auth_app:signin')
@_perm_required('homebuyer.delete_propertyvideo')
def video_delete(request, pk):
    video_obj = get_object_or_404(PropertyVideo, pk=pk)
    if request.method == 'POST':
        title = video_obj.title
        _log_admin_action(request, video_obj, DELETION, 'Deleted property video from dashboard.')
        video_obj.delete()
        messages.success(request, f'"{title}" has been removed.')
        return redirect('admin:video_list')
    return render(request, 'admin/confirm_delete.html', {
        'page_title': 'Remove house video',
        'active_nav': 'videos',
        'object_name': video_obj.title,
        'object_kind': 'house video',
        'cancel_url': reverse('admin:video_list'),
    })
