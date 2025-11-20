# events/admin_views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from django.http import JsonResponse, HttpResponse
from .models import Event, Category, Subcategory, Nomination, Vote, VotingPeriod, RSVP, AuditLog
import csv

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_admin:
            messages.error(request, 'Admin access required')
            return redirect('admin_login')
        return view_func(request, *args, **kwargs)
    return wrapper

@admin_required
def admin_dashboard_view(request):
    events = Event.objects.all().annotate(
        nomination_count=Count('nominations'),
        vote_count=Count('votes')
    )
    
    context = {
        'events': events,
        'total_events': events.count(),
        'total_nominations': Nomination.objects.count(),
        'total_votes': Vote.objects.count(),
    }
    return render(request, 'admin/dashboard.html', context)

@admin_required
def manage_event_view(request, slug=None):
    if slug:
        event = get_object_or_404(Event, slug=slug)
    else:
        event = None
    
    if request.method == 'POST':
        name = request.POST.get('name')
        slug_field = request.POST.get('slug')
        description = request.POST.get('description')
        event_date = request.POST.get('event_date')
        primary_color = request.POST.get('primary_color')
        secondary_color = request.POST.get('secondary_color')
        logo = request.FILES.get('logo')
        banner = request.FILES.get('banner')
        
        if event:
            event.name = name
            event.slug = slug_field
            event.description = description
            event.event_date = event_date
            event.primary_color = primary_color
            event.secondary_color = secondary_color
            if logo:
                event.logo = logo
            if banner:
                event.banner = banner
            event.save()
            
            AuditLog.objects.create(
                user=request.user,
                action='Event Updated',
                details=f'Updated event: {event.name}'
            )
            messages.success(request, 'Event updated successfully')
        else:
            event = Event.objects.create(
                name=name,
                slug=slug_field,
                description=description,
                event_date=event_date,
                primary_color=primary_color,
                secondary_color=secondary_color,
                logo=logo,
                banner=banner
            )
            
            AuditLog.objects.create(
                user=request.user,
                action='Event Created',
                details=f'Created event: {event.name}'
            )
            messages.success(request, 'Event created successfully')
        
        return redirect('admin_event_detail', slug=event.slug)
    
    return render(request, 'admin/manage_event.html', {'event': event})

@admin_required
def admin_event_detail_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    categories = event.categories.all().annotate(
        nomination_count=Count('nominations'),
        vote_count=Count('votes')
    )
    
    context = {
        'event': event,
        'categories': categories,
    }
    return render(request, 'admin/event_detail.html', context)

@admin_required
def manage_categories_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    categories = event.categories.all()
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        order = request.POST.get('order', 0)
        
        Category.objects.create(
            event=event,
            name=name,
            description=description,
            order=order
        )
        
        AuditLog.objects.create(
            user=request.user,
            action='Category Created',
            details=f'Created category: {name} for event {event.name}'
        )
        messages.success(request, 'Category created successfully')
        return redirect('manage_categories', slug=slug)
    
    context = {
        'event': event,
        'categories': categories,
    }
    return render(request, 'admin/manage_categories.html', context)

@admin_required
def manage_nominations_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    nominations = event.nominations.select_related('category', 'subcategory', 'submitted_by')
    
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        nominations = nominations.filter(status=status_filter)
    
    context = {
        'event': event,
        'nominations': nominations,
        'status_filter': status_filter,
    }
    return render(request, 'admin/manage_nominations.html', context)

@admin_required
def approve_nomination_view(request, nomination_id):
    nomination = get_object_or_404(Nomination, id=nomination_id)
    nomination.status = 'approved'
    nomination.save()
    
    AuditLog.objects.create(
        user=request.user,
        action='Nomination Approved',
        details=f'Approved nomination: {nomination.nominee_name}'
    )
    messages.success(request, f'Nomination for {nomination.nominee_name} approved')
    return redirect('manage_nominations', slug=nomination.event.slug)

@admin_required
def reject_nomination_view(request, nomination_id):
    nomination = get_object_or_404(Nomination, id=nomination_id)
    nomination.status = 'rejected'
    nomination.save()
    
    AuditLog.objects.create(
        user=request.user,
        action='Nomination Rejected',
        details=f'Rejected nomination: {nomination.nominee_name}'
    )
    messages.success(request, f'Nomination for {nomination.nominee_name} rejected')
    return redirect('manage_nominations', slug=nomination.event.slug)

@admin_required
def analytics_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    
    # Vote counts by category
    category_votes = event.categories.annotate(
        vote_count=Count('votes')
    ).values('name', 'vote_count')
    
    # Top nominees
    top_nominees = Nomination.objects.filter(
        event=event,
        status='approved'
    ).annotate(
        vote_count=Count('votes')
    ).order_by('-vote_count')[:10]
    
    # RSVP counts
    rsvp_count = event.rsvps.count()
    physical_count = event.rsvps.filter(attendance_type='physical').count()
    virtual_count = event.rsvps.filter(attendance_type='virtual').count()
    
    context = {
        'event': event,
        'category_votes': list(category_votes),
        'top_nominees': top_nominees,
        'rsvp_count': rsvp_count,
        'physical_count': physical_count,
        'virtual_count': virtual_count,
    }
    return render(request, 'admin/analytics.html', context)

@admin_required
def reveal_winners_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    
    if request.method == 'POST':
        event.results_announced = True
        event.save()
        
        AuditLog.objects.create(
            user=request.user,
            action='Winners Revealed',
            details=f'Revealed winners for event: {event.name}'
        )
        messages.success(request, 'Winners revealed to the public!')
        return redirect('admin_event_detail', slug=slug)
    
    # Get winners for each category
    categories_with_winners = []
    for category in event.categories.all():
        winner = Nomination.objects.filter(
            category=category,
            event=event,
            status='approved'
        ).annotate(
            vote_count=Count('votes')
        ).order_by('-vote_count').first()
        
        if winner:
            categories_with_winners.append({
                'category': category,
                'winner': winner,
                'vote_count': winner.vote_count
            })
    
    context = {
        'event': event,
        'categories_with_winners': categories_with_winners,
    }
    return render(request, 'admin/reveal_winners.html', context)

@admin_required
def export_votes_view(request, slug):
    event = get_object_or_404(Event, slug=slug)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{event.slug}_votes.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Category', 'Nominee', 'Voter Email', 'Vote Date', 'IP Address'])
    
    votes = Vote.objects.filter(event=event).select_related('category', 'nomination', 'user')
    for vote in votes:
        writer.writerow([
            vote.category.name,
            vote.nomination.nominee_name,
            vote.user.email,
            vote.created_at,
            vote.ip_address
        ])
    
    return response

@admin_required
def audit_logs_view(request):
    logs = AuditLog.objects.all().order_by('-created_at')[:100]
    return render(request, 'admin/audit_logs.html', {'logs': logs})