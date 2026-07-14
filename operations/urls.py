from django.urls import path

from . import views

app_name = 'operations'

urlpatterns = [
    path('probe/heartbeat/', views.heartbeat, name='probe-heartbeat'),
    path('probe/alert/', views.alert_signal, name='probe-alert'),
]
