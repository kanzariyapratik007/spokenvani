from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.core.models import Branch
from apps.academics.models import Course


class Inquiry(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('demo_scheduled', 'Demo Scheduled'),
        ('demo_completed', 'Demo Completed'),
        ('follow_up', 'Follow-up'),
        ('converted', 'Converted'),
        ('lost', 'Lost'),
    ]
    MODE_CHOICES = [
        ('online', 'Live Online'),
        ('offline', 'Offline Classroom'),
        ('personal', '1-on-1 Coaching'),
        ('undecided', 'Need Guidance'),
    ]
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, db_index=True)
    email = models.EmailField(blank=True)
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='inquiries')
    preferred_mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='online')
    preferred_time = models.CharField(max_length=80, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='inquiries')
    source = models.CharField(max_length=60, default='website_demo_form')
    utm_source = models.CharField(max_length=100, blank=True)
    utm_medium = models.CharField(max_length=100, blank=True)
    utm_campaign = models.CharField(max_length=100, blank=True)
    landing_page = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='new')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_inquiries')
    last_contact_at = models.DateTimeField(null=True, blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    consent_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Inquiries'

    def __str__(self):
        return f"{self.name} ({self.phone}) — {self.get_status_display()}"


class FollowUp(models.Model):
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name='follow_ups')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    channel = models.CharField(max_length=30, default='call', choices=[('call', 'Phone Call'), ('whatsapp', 'WhatsApp'), ('email', 'Email'), ('walk_in', 'Walk-in')])
    outcome = models.TextField()
    next_follow_up_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Follow-up for {self.inquiry.name} ({self.channel})"


class DemoBooking(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('no_show', 'No Show'),
        ('rescheduled', 'Rescheduled'),
        ('cancelled', 'Cancelled'),
    ]
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name='demos')
    trainer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='demo_sessions')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    mode = models.CharField(max_length=20, default='online')
    scheduled_at = models.DateTimeField()
    meeting_or_room = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    outcome_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f"Demo: {self.inquiry.name} at {self.scheduled_at:%d %b %H:%M}"
