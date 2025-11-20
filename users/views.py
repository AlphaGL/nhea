# users/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .models import CustomUser
from events.models import Event, AuditLog

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
            return redirect('signup')
        
        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken')
            return redirect('signup')
        
        # Create user and log them in immediately
        user = CustomUser.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        
        messages.success(request, 'Account created successfully!')
        return redirect('public_dashboard')
    
    return render(request, 'signup.html')

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            user = CustomUser.objects.get(email=email)
            user = authenticate(request, username=user.username, password=password)
            
            if user:
                login(request, user)
                
                # Log the login
                AuditLog.objects.create(
                    user=user,
                    action='User Login',
                    details=f'{user.email} logged in',
                    ip_address=get_client_ip(request)
                )
                
                # Check if user is admin or superuser
                if user.is_admin or user.is_superuser:
                    return redirect('admin_dashboard')
                return redirect('public_dashboard')
            else:
                messages.error(request, 'Invalid credentials')
        except CustomUser.DoesNotExist:
            messages.error(request, 'Email not found')
    
    return render(request, 'login.html')

def admin_login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            # Check for both is_admin and is_superuser
            user = CustomUser.objects.get(email=email)
            
            # Verify user is either admin or superuser
            if not (user.is_admin or user.is_superuser):
                messages.error(request, 'Admin account not found')
                return render(request, 'admin_login.html')
            
            user = authenticate(request, username=user.username, password=password)
            
            if user:
                login(request, user)
                AuditLog.objects.create(
                    user=user,
                    action='Admin Login',
                    details=f'Admin {user.email} logged in',
                    ip_address=get_client_ip(request)
                )
                return redirect('admin_dashboard')
            else:
                messages.error(request, 'Invalid admin credentials')
        except CustomUser.DoesNotExist:
            messages.error(request, 'Admin account not found')
    
    return render(request, 'admin_login.html')

def logout_view(request):
    logout(request)
    return redirect('home')