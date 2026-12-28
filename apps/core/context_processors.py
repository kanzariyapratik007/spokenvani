from django.conf import settings
from apps.academics.models import Course
from apps.cms.models import Testimonial
from apps.core.models import SiteSettings, Branch, Notification
from apps.core.permissions import get_user_role


def site_context(request):
    site = SiteSettings.objects.first()
    if not site:
        phone = getattr(settings, 'SPOKENVANI_PHONE', '+91 76809 27772')
        whatsapp = getattr(settings, 'SPOKENVANI_WHATSAPP', '917680927772')
        email = getattr(settings, 'SPOKENVANI_EMAIL', 'hello@spokenvani.com')
        site_data = {
            'brand_name': 'SpokenVani',
            'domain': 'spokenvani.com',
            'tagline': 'Your voice. Your confidence. Your future.',
            'primary_phone': phone,
            'whatsapp_number': whatsapp,
            'primary_email': email,
            'seo_title': 'SpokenVani — Speak English with Confidence',
            'seo_description': 'Build real-world English fluency and communication confidence with SpokenVani.',
        }
    else:
        site_data = site

    unread_notifications = 0
    user_role = None
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(user=request.user, is_read=False).count()
        user_role = get_user_role(request.user)

    return {
        'site': site_data,
        'all_branches': Branch.objects.filter(status='active'),
        'nav_courses': Course.objects.filter(status='published'),
        'top_reviews': (
            Testimonial.objects.filter(is_published=True, verified=True)
            .exclude(student_display_name__in={'Riya Desai', 'Ankit Verma'})[:10]
        ),
        'unread_notifications': unread_notifications,
        'user_role': user_role,
        'client_phone_raw': '7680927772',
        'client_phone_display': '+91 76809 27772',
        'client_whatsapp_url': 'https://wa.me/917680927772',
    }
