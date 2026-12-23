
from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_complaint, name='submit_complaint'),
    path('my/', views.my_complaints, name='my_complaints'),
    path('track/', views.track_complaint, name='track_complaint'),
    path(
        'track/<uuid:tracking_id>/',
        views.complaint_detail,
        name='complaint_detail'
    ),
]
