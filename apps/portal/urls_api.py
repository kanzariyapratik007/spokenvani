from django.urls import path
from apps.portal import api_views

urlpatterns = [
    path('public/courses/', api_views.api_public_courses, name='api_public_courses'),
    path('public/inquiries/', api_views.api_public_inquiry, name='api_public_inquiry'),
    path('analytics/event/', api_views.api_analytics_event, name='api_analytics_event'),
    path('attendance/mark/', api_views.api_mark_attendance, name='api_mark_attendance'),
]
