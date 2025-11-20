# events/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone
from .models import Event, Category, Nomination, Vote, VotingPeriod, RSVP, AuditLog

def home_view(request):
    events = Event.objects.filter(is_active=True).order_by('-event_date')
    return render(request, 'home.html', {'events': events})

@login_required
def public_dashboard_view(request):
    events = Event.objects.filter(is_active=True)
    return render(request, 'public_dashboard.html', {'events': events})

@login_required
def event_detail_view(request, slug):
    event = get_object_or_404(Event, slug=slug, is_active=True)
    categories = event.categories.all()
    
    # Check if voting is active
    voting_active = VotingPeriod.objects.filter(
        event=event,
        is_active=True,
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    ).exists()
    
    context = {
        'event': event,
        'categories': categories,
        'voting_active': voting_active,
    }
    return render(request, 'event_detail.html', context)

@login_required
def voting_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    categories = event.categories.prefetch_related('nominations')
    
    # Get user's votes
    user_votes = Vote.objects.filter(user=request.user, event=event).values_list('category_id', flat=True)
    
    if request.method == 'POST':
        nomination_id = request.POST.get('nomination_id')
        nomination = get_object_or_404(Nomination, id=nomination_id, status='approved')
        
        # Check if already voted in this category
        if Vote.objects.filter(user=request.user, category=nomination.category, event=event).exists():
            messages.error(request, 'You have already voted in this category')
        else:
            Vote.objects.create(
                user=request.user,
                nomination=nomination,
                category=nomination.category,
                event=event,
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Vote cast for {nomination.nominee_name}!')
            
            # Log the vote
            AuditLog.objects.create(
                user=request.user,
                action='Vote Cast',
                details=f'Voted for {nomination.nominee_name} in {nomination.category.name}',
                ip_address=get_client_ip(request)
            )
        
        return redirect('voting', slug=slug)
    
    context = {
        'event': event,
        'categories': categories,
        'user_votes': user_votes,
    }
    return render(request, 'voting.html', context)

@login_required
def submit_nomination_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    categories = event.categories.all()
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        subcategory_id = request.POST.get('subcategory')
        nominee_name = request.POST.get('nominee_name')
        nominee_title = request.POST.get('nominee_title')
        nominee_organization = request.POST.get('nominee_organization')
        nominee_bio = request.POST.get('nominee_bio')
        nominee_image = request.FILES.get('nominee_image')
        
        category = get_object_or_404(Category, id=category_id)
        
        nomination = Nomination.objects.create(
            event=event,
            category=category,
            subcategory_id=subcategory_id if subcategory_id else None,
            nominee_name=nominee_name,
            nominee_title=nominee_title,
            nominee_organization=nominee_organization,
            nominee_bio=nominee_bio,
            nominee_image=nominee_image,
            submitted_by=request.user,
            status='pending'
        )
        
        messages.success(request, 'Nomination submitted successfully!')
        return redirect('event_detail', slug=slug)
    
    context = {
        'event': event,
        'categories': categories,
    }
    return render(request, 'submit_nomination.html', context)

@login_required
def rsvp_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        attendance_type = request.POST.get('attendance_type')
        
        RSVP.objects.get_or_create(
            event=event,
            user=request.user,
            defaults={
                'full_name': full_name,
                'email': email,
                'phone': phone,
                'attendance_type': attendance_type
            }
        )
        
        messages.success(request, 'RSVP submitted successfully!')
        return redirect('event_detail', slug=slug)
    
    return render(request, 'rsvp.html', {'event': event})