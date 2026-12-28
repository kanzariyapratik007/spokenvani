from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.academics.models import Course, CourseCategory, Batch
from apps.cms.models import BlogPost, ContactMessage, DynamicPage, FAQ, Testimonial, TrainerProfile
from apps.core.models import Branch
from apps.crm.models import Inquiry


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
    courses = Course.objects.filter(status='published').select_related('category')[:5]
    trainers = TrainerProfile.objects.filter(status='published')[:3]
    testimonials = Testimonial.objects.filter(is_published=True).select_related('course')
    faqs = FAQ.objects.filter(is_published=True)[:5]
    branches = Branch.objects.filter(status='active')
    return render(request, 'website/online_classes.html', {
        'courses': courses,
        'trainers': trainers,
        'testimonials': testimonials,
        'faqs': faqs,
        'branches': branches,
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
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /app/',
        'Disallow: /api/',
        'Disallow: /django-admin/',
        f'Sitemap: {request.build_absolute_uri("/sitemap.xml")}',
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain')


def google_verification_view(request):
    return HttpResponse('google-site-verification: google38416d9b53a3f500.html', content_type='text/html')


def sitemap_xml_view(request):
    high_priority = {'/', '/online-spoken-english-classes-in-india/', '/courses/'}
    urls = [
        '/', '/online-spoken-english-classes-in-india/', '/courses/', '/about/',
        '/trainers/', '/reviews/', '/blogs/', '/branches/', '/contact/', '/book-demo/',
    ]
    for c in Course.objects.filter(status='published'):
        urls.append(f'/courses/{c.slug}/')
    for b in BlogPost.objects.filter(status='published'):
        urls.append(f'/blogs/{b.slug}/')
    for br in Branch.objects.filter(status='active'):
        urls.append(f'/branches/{br.slug}/')

    xml_items = ''.join(
        f'<url><loc>{request.build_absolute_uri(u)}</loc><lastmod>{timezone.localdate().isoformat()}</lastmod><changefreq>weekly</changefreq><priority>{"1.0" if u in high_priority else "0.8"}</priority></url>'
        for u in urls
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml_items}</urlset>'
    return HttpResponse(xml, content_type='application/xml')
