from django.conf import settings
from django.db import models
from django.utils import timezone


class Branch(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('coming_soon', 'Coming Soon'),
        ('inactive', 'Inactive'),
    ]
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, default='Gujarat')
    address = models.TextField(blank=True, help_text='Verified branch street address')
    postal_code = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=30, default='+91 76809 27772')
    email = models.EmailField(default='hello@spokenvani.com')
    opening_hours = models.CharField(max_length=150, default='Mon–Sat · 8:00 AM – 8:00 PM')
    facilities = models.JSONField(default=list, blank=True)
    map_embed_url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'name']
        verbose_name_plural = 'Branches'

    def __str__(self):
        return f"{self.name} ({self.city})"


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('super_admin', 'Super Admin'),
        ('branch_admin', 'Branch Admin'),
        ('counsellor', 'Counsellor'),
        ('trainer', 'Trainer'),
        ('accountant', 'Accountant'),
        ('student', 'Student'),
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='staff_members')
    phone = models.CharField(max_length=30, blank=True)
    avatar_initials = models.CharField(max_length=4, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def display_initials(self):
        if self.avatar_initials:
            return self.avatar_initials.upper()
        name = (self.user.get_full_name() or self.user.username).strip()
        parts = name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return name[:2].upper()


class SiteSettings(models.Model):
    brand_name = models.CharField(max_length=100, default='SpokenVani')
    domain = models.CharField(max_length=100, default='spokenvani.com')
    tagline = models.CharField(max_length=200, default='Your voice. Your confidence. Your future.')
    primary_phone = models.CharField(max_length=30, default='+91 76809 27772')
    whatsapp_number = models.CharField(max_length=20, default='917680927772')
    primary_email = models.EmailField(default='hello@spokenvani.com')
    seo_title = models.CharField(max_length=160, default='SpokenVani — Speak English with Confidence')
    seo_description = models.TextField(default='Build real-world English fluency and communication confidence with SpokenVani. Live online & classroom English speaking classes.')
    maintenance_mode = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.brand_name


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=120)
    entity_type = models.CharField(max_length=60)
    entity_id = models.CharField(max_length=60, blank=True)
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {self.action} ({self.entity_type})"


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} -> {self.user.username}"
