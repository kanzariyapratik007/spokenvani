from django.urls import path
from apps.portal import views_public

urlpatterns = [
    path('', views_public.home_view, name='home'),
    path('courses/', views_public.courses_list_view, name='courses_list'),
    path('courses/<slug:slug>/', views_public.course_detail_view, name='course_detail'),
    path('online-spoken-english-classes-in-india/', views_public.online_classes_view, name='online_classes_india'),
    path('online-english-classes/', views_public.online_classes_redirect_view, name='online_classes'),
    path('about/', views_public.about_view, name='about'),
    path('trainers/', views_public.trainers_view, name='trainers'),
    path('reviews/', views_public.reviews_view, name='reviews'),
    path('blogs/', views_public.blogs_list_view, name='blogs_list'),
    path('blogs/<slug:slug>/', views_public.blog_detail_view, name='blog_detail'),
    path('branches/', views_public.branches_list_view, name='branches_list'),
    path('branches/<slug:slug>/', views_public.branch_detail_view, name='branch_detail'),
    path('contact/', views_public.contact_view, name='contact'),
    path('book-demo/', views_public.book_demo_view, name='book_demo'),
    path('search/', views_public.search_view, name='search'),
    path('privacy-policy/', views_public.legal_page_view, {'slug': 'privacy-policy'}, name='privacy_policy'),
    path('terms-and-conditions/', views_public.legal_page_view, {'slug': 'terms-and-conditions'}, name='terms_conditions'),
    path('robots.txt', views_public.robots_txt_view, name='robots_txt'),
    path('sitemap.xml', views_public.sitemap_xml_view, name='sitemap_xml'),
    path('google38416d9b53a3f500.html', views_public.google_verification_view, name='google_verification'),
]
