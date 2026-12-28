from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apps.core.permissions import get_user_role, log_audit

User = get_user_model()


def login_view(request):
    if request.user.is_authenticated:
        return redirect('/app/redirect/')

    error = None
    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        username = identifier
        if '@' in identifier:
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched:
                username = matched.username
        else:
            matched = User.objects.filter(username__iexact=identifier).first()
            if matched:
                username = matched.username
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            log_audit(request, 'User logged in', 'Auth', user.id, f'Username: {username}')
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('/app/redirect/')
        error = 'Invalid username or password. Please check your credentials.'

    return render(request, 'auth/login.html', {'error': error})


def logout_view(request):
    if request.user.is_authenticated:
        log_audit(request, 'User logged out', 'Auth', request.user.id)
        logout(request)
        messages.success(request, 'You have been signed out safely.')
    return redirect('/app/login/')


@login_required
def role_redirect_view(request):
    role = get_user_role(request.user)
    if role == 'trainer':
        return redirect('/app/trainer/')
    if role == 'student':
        return redirect('/app/student/')
    return redirect('/app/admin/')
