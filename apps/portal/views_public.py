import os
from datetime import datetime
from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.academics.models import Course, CourseCategory, Batch
from apps.cms.models import BlogPost, ContactMessage, DynamicPage, FAQ, Testimonial, TrainerProfile
from apps.core.models import Branch, SiteSettings
from apps.crm.models import Inquiry

SEEDED_PLACEHOLDER_TRAINERS = {'Meera Kulkarni', 'Arjun Shah', 'Kavya Mehta'}
SEEDED_PLACEHOLDER_TESTIMONIALS = {'Riya Desai', 'Ankit Verma'}


def _production_base_url():
    site = SiteSettings.objects.first()
    domain = (site.domain if site and site.domain else 'spokenvani.com').strip().rstrip('/')
    if domain.startswith('http://') or domain.startswith('https://'):
        return domain
    return f'https://{domain}'


def home_view(request):
    courses = Course.objects.filter(status='published').select_related('category')[:5]
    trainers = TrainerProfile.objects.filter(status='published')[:3]
    testimonials = Testimonial.objects.filter(is_published=True).select_related('course')
    faqs = FAQ.objects.filter(is_published=True)[:5]
    branches = Branch.objects.filter(status='active')
    return render(request, 'website/home.html', {
        'courses': courses,
        'trainers': trainers,
        'testimonials': testimonials,
        'faqs': faqs,
        'branches': branches,
        'all_courses_for_form': Course.objects.filter(status='published'),
    })


def courses_list_view(request):
    qs = Course.objects.filter(status='published').select_related('category')
    q = request.GET.get('q', '').strip()
    level = request.GET.get('level', '').strip()
    mode = request.GET.get('mode', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', 'order')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(audience__icontains=q))
    if level:
        qs = qs.filter(level=level)
    if category_slug:
        qs = qs.filter(category__slug=category_slug)
    if sort == 'title':
        qs = qs.order_by('title')
    else:
        qs = qs.order_by('display_order', 'title')

    courses = list(qs)
    if mode:
        courses = [c for c in courses if any(mode.lower() in m.lower() for m in (c.delivery_modes or []))]

    return render(request, 'website/courses.html', {
        'courses': courses,
        'categories': CourseCategory.objects.all(),
        'q': q,
        'selected_level': level,
        'selected_mode': mode,
        'selected_category': category_slug,
        'selected_sort': sort,
    })


def course_detail_view(request, slug):
    course = get_object_or_404(Course, slug=slug, status='published')
    batches = Batch.objects.filter(course=course, status__in=['active', 'upcoming']).select_related('branch', 'trainer')
    related_courses = Course.objects.filter(status='published').exclude(id=course.id)[:3]
    trainers = TrainerProfile.objects.filter(status='published')[:2]
    faqs = FAQ.objects.filter(is_published=True)[:4]
    testimonials = Testimonial.objects.filter(is_published=True, course=course)[:2]
    if not testimonials:
        testimonials = Testimonial.objects.filter(is_published=True)[:2]

    return render(request, 'website/course_detail.html', {
        'course': course,
        'batches': batches,
        'related_courses': related_courses,
        'trainers': trainers,
        'faqs': faqs,
        'testimonials': testimonials,
        'branches': Branch.objects.filter(status='active'),
    })


def online_classes_redirect_view(request):
    return redirect('/online-spoken-english-classes-in-india/', permanent=True)


def online_classes_view(request):
    courses = list(Course.objects.filter(status='published').select_related('category')[:5])
    fees = [c.fee_amount for c in courses if c.fee_amount is not None]
    min_fee = min(fees) if fees else None
    max_fee = max(fees) if fees else None
    entry_courses = [c for c in courses if c.fee_amount is not None and c.fee_amount <= 8500]
    entry_max_fee = max((c.fee_amount for c in entry_courses), default=None)

    trainers = (
        TrainerProfile.objects.filter(status='published')
        .exclude(display_name__in=SEEDED_PLACEHOLDER_TRAINERS)
        .exclude(verified_experience__iexact='[Add verified years]')[:3]
    )
    testimonials = (
        Testimonial.objects.filter(is_published=True, verified=True)
        .exclude(student_display_name__in=SEEDED_PLACEHOLDER_TESTIMONIALS)
        .select_related('course')
    )
    faqs = FAQ.objects.filter(is_published=True)[:5]
    branches = Branch.objects.filter(status='active')
    resource_slugs = [
        'how-to-stop-translating-in-your-head',
        'common-indian-english-grammar-mistakes',
        'prepositions-made-simple-in-on-at',
        'building-vocabulary-without-flashcards',
        'pronunciation-clarity-for-indian-speakers',
        '5-frameworks-for-confident-job-interviews',
        'business-english-phrases-for-meetings',
        '30-day-daily-english-speaking-routine',
    ]
    matched_posts = {
        p.slug: p
        for p in BlogPost.objects.filter(status='published', slug__in=resource_slugs)
    }
    resource_posts = [matched_posts[s] for s in resource_slugs if s in matched_posts]
    if len(resource_posts) < 6:
        existing_ids = [p.id for p in resource_posts]
        extra = list(BlogPost.objects.filter(status='published').exclude(id__in=existing_ids)[: 6 - len(resource_posts)])
        resource_posts.extend(extra)

    return render(request, 'website/online_classes.html', {
        'courses': courses,
        'min_fee': min_fee,
        'max_fee': max_fee,
        'entry_max_fee': entry_max_fee,
        'entry_courses': entry_courses,
        'trainers': trainers,
        'testimonials': testimonials,
        'faqs': faqs,
        'branches': branches,
        'resource_posts': resource_posts[:6],
        'all_courses_for_form': Course.objects.filter(status='published'),
    })


def about_view(request):
    trainers = TrainerProfile.objects.filter(status='published')[:3]
    branches = Branch.objects.filter(status='active')
    return render(request, 'website/about.html', {
        'trainers': trainers,
        'branches': branches,
    })


def trainers_view(request):
    trainers = TrainerProfile.objects.filter(status='published').select_related('branch')
    return render(request, 'website/trainers.html', {'trainers': trainers})


def reviews_view(request):
    review_type = request.GET.get('type', '').strip()
    qs = Testimonial.objects.filter(is_published=True).select_related('course')
    if review_type == 'video':
        qs = qs.filter(Q(video_file__isnull=False) & ~Q(video_file='') | ~Q(video_url=''))
    elif review_type == 'text':
        qs = qs.filter((Q(video_file__isnull=True) | Q(video_file='')) & Q(video_url=''))
    return render(request, 'website/reviews.html', {
        'reviews': qs,
        'review_type': review_type,
    })


def blogs_list_view(request):
    qs = BlogPost.objects.filter(status='published')
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(content__icontains=q))
    if cat:
        qs = qs.filter(category__iexact=cat)
    featured = BlogPost.objects.filter(status='published', is_featured=True).first()
    categories = BlogPost.objects.filter(status='published').order_by('category').values_list('category', flat=True).distinct()
    return render(request, 'website/blogs.html', {
        'posts': qs,
        'featured': featured,
        'categories': categories,
        'q': q,
        'selected_cat': cat,
    })


def blog_detail_view(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, status='published')
    related = BlogPost.objects.filter(status='published').exclude(id=post.id)[:3]
    return render(request, 'website/blog_detail.html', {
        'post': post,
        'related': related,
    })


def branches_list_view(request):
    branches = Branch.objects.filter(status='active')
    return render(request, 'website/branches.html', {'branches': branches})


def branch_detail_view(request, slug):
    branch = get_object_or_404(Branch, slug=slug, status='active')
    batches = Batch.objects.filter(branch=branch, status__in=['active', 'upcoming']).select_related('course', 'trainer')
    return render(request, 'website/branch_detail.html', {
        'branch': branch,
        'batches': batches,
    })


def contact_view(request):
    submitted = False
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message_text = request.POST.get('message', '').strip()
        branch_id = request.POST.get('branch')
        if name and phone and message_text:
            branch = Branch.objects.filter(id=branch_id).first() if branch_id else None
            ContactMessage.objects.create(
                name=name,
                phone=phone,
                email=email,
                branch=branch,
                subject=subject or 'General Enquiry',
                message=message_text,
            )
            submitted = True
        else:
            messages.error(request, 'Please fill in your name, phone number, and message.')

    return render(request, 'website/contact.html', {
        'branches': Branch.objects.filter(status='active'),
        'submitted': submitted,
    })


def book_demo_view(request):
    submitted = False
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        course_slug = request.POST.get('course', '').strip()
        preferred_mode = request.POST.get('preferred_mode', 'online')
        preferred_time = request.POST.get('preferred_time', '')
        branch_slug = request.POST.get('branch', '')
        if name and phone:
            course = Course.objects.filter(slug=course_slug).first()
            branch = Branch.objects.filter(slug=branch_slug).first()
            Inquiry.objects.create(
                name=name,
                phone=phone,
                email=email,
                course=course,
                preferred_mode=preferred_mode,
                preferred_time=preferred_time,
                branch=branch,
                source='book_demo_page',
                utm_source=request.GET.get('utm_source', ''),
                utm_medium=request.GET.get('utm_medium', ''),
                utm_campaign=request.GET.get('utm_campaign', ''),
                landing_page=request.path,
            )
            submitted = True
        else:
            messages.error(request, 'Please enter your name and mobile number.')

    return render(request, 'website/book_demo.html', {
        'courses': Course.objects.filter(status='published'),
        'branches': Branch.objects.filter(status='active'),
        'submitted': submitted,
    })


def search_view(request):
    q = request.GET.get('q', '').strip()
    courses = Course.objects.filter(status='published')
    blogs = BlogPost.objects.filter(status='published')
    branches = Branch.objects.filter(status='active')
    if q:
        courses = courses.filter(Q(title__icontains=q) | Q(summary__icontains=q))
        blogs = blogs.filter(Q(title__icontains=q) | Q(excerpt__icontains=q))
        branches = branches.filter(Q(name__icontains=q) | Q(city__icontains=q))
    else:
        courses = courses.none()
        blogs = blogs.none()
        branches = branches.none()

    return render(request, 'website/search.html', {
        'q': q,
        'courses': courses,
        'blogs': blogs,
        'branches': branches,
    })


def legal_page_view(request, slug):
    page = DynamicPage.objects.filter(slug=slug, is_published=True).first()
    return render(request, 'website/legal.html', {'page': page, 'slug': slug})


def robots_txt_view(request):
    base_url = _production_base_url()
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /app/',
        'Disallow: /api/',
        'Disallow: /django-admin/',
        'Disallow: /search/',
        f'Sitemap: {base_url}/sitemap.xml',
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain')


def google_verification_view(request):
    return HttpResponse('google-site-verification: google38416d9b53a3f500.html', content_type='text/html')


def _template_lastmod(template_rel_path):
    full_path = os.path.join(settings.BASE_DIR, 'templates', template_rel_path)
    if os.path.exists(full_path):
        return datetime.fromtimestamp(os.path.getmtime(full_path), tz=timezone.get_current_timezone()).date().isoformat()
    return None


def sitemap_xml_view(request):
    base_url = _production_base_url()
    static_entries = [
        ('/', 'website/home.html', '1.0'),
        ('/online-spoken-english-classes-in-india/', 'website/online_classes.html', '1.0'),
        ('/courses/', 'website/courses.html', '1.0'),
        ('/about/', 'website/about.html', '0.8'),
        ('/trainers/', 'website/trainers.html', '0.8'),
        ('/reviews/', 'website/reviews.html', '0.8'),
        ('/blogs/', 'website/blogs.html', '0.8'),
        ('/branches/', 'website/branches.html', '0.8'),
        ('/contact/', 'website/contact.html', '0.8'),
        ('/book-demo/', 'website/book_demo.html', '0.8'),
    ]
    items = []
    for path_url, tpl, prio in static_entries:
        lastmod = _template_lastmod(tpl)
        lastmod_tag = f'<lastmod>{lastmod}</lastmod>' if lastmod else ''
        items.append(f'<url><loc>{base_url}{path_url}</loc>{lastmod_tag}<changefreq>weekly</changefreq><priority>{prio}</priority></url>')

    for c in Course.objects.filter(status='published'):
        lastmod = c.updated_at.date().isoformat() if c.updated_at else ''
        lastmod_tag = f'<lastmod>{lastmod}</lastmod>' if lastmod else ''
        items.append(f'<url><loc>{base_url}/courses/{c.slug}/</loc>{lastmod_tag}<changefreq>weekly</changefreq><priority>0.8</priority></url>')
    for b in BlogPost.objects.filter(status='published'):
        lastmod = b.published_at.date().isoformat() if b.published_at else ''
        lastmod_tag = f'<lastmod>{lastmod}</lastmod>' if lastmod else ''
        items.append(f'<url><loc>{base_url}/blogs/{b.slug}/</loc>{lastmod_tag}<changefreq>weekly</changefreq><priority>0.8</priority></url>')
    for br in Branch.objects.filter(status='active'):
        lastmod = br.created_at.date().isoformat() if br.created_at else ''
        lastmod_tag = f'<lastmod>{lastmod}</lastmod>' if lastmod else ''
        items.append(f'<url><loc>{base_url}/branches/{br.slug}/</loc>{lastmod_tag}<changefreq>weekly</changefreq><priority>0.8</priority></url>')

    xml_items = ''.join(items)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml_items}</urlset>'
    return HttpResponse(xml, content_type='application/xml')
