from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.core.models import Branch
from apps.academics.models import Course


class TrainerProfile(models.Model):
    STATUS_CHOICES = [
        ('published', 'Published'),
        ('draft', 'Draft'),
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='trainer_profile')
    display_name = models.CharField(max_length=120)
    photo = models.ImageField(upload_to='trainers/', blank=True, null=True)
    specializations = models.CharField(max_length=200, help_text='e.g. Spoken English · Pronunciation')
    verified_experience = models.CharField(max_length=80, default='[Add verified years]')
    bio = models.TextField()
    intro_media_url = models.URLField(blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    avatar_color = models.CharField(max_length=20, default='#315c4d')
    display_order = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')

    class Meta:
        ordering = ['display_order', 'display_name']

    def __str__(self):
        return self.display_name


class BlogPost(models.Model):
    STATUS_CHOICES = [
        ('published', 'Published'),
        ('draft', 'Draft'),
    ]
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=80, default='Fluency Tips')
    banner_image = models.ImageField(upload_to='blogs/', blank=True, null=True)
    banner_theme = models.CharField(max_length=30, default='forest')
    excerpt = models.TextField()
    content = models.TextField()
    author_name = models.CharField(max_length=120, default='SpokenVani Editorial Team')
    reading_time_mins = models.PositiveIntegerField(default=4)
    is_featured = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.TextField(blank=True)
    published_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-published_at']

    def __str__(self):
        return self.title


class FAQ(models.Model):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    category = models.CharField(max_length=80, default='General')
    order = models.PositiveIntegerField(default=1)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class Testimonial(models.Model):
    student_display_name = models.CharField(max_length=120)
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True)
    quote = models.TextField()
    video_url = models.URLField(blank=True, help_text='Optional YouTube or MP4 video URL')
    video_file = models.FileField(upload_to='testimonials/', blank=True, null=True)
    source_label = models.CharField(max_length=120, default='With permission')
    rating = models.PositiveIntegerField(default=5)
    verified = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student_display_name} ({self.rating}★)"


class DynamicPage(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    body = models.TextField()
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.TextField(blank=True)
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class ContactMessage(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('resolved', 'Resolved'),
    ]
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    subject = models.CharField(max_length=160, blank=True)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class AnalyticsEvent(models.Model):
    event_name = models.CharField(max_length=60, db_index=True)
    page_path = models.CharField(max_length=255, blank=True)
    course_slug = models.CharField(max_length=120, blank=True)
    utm_source = models.CharField(max_length=100, blank=True)
    utm_medium = models.CharField(max_length=100, blank=True)
    utm_campaign = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
