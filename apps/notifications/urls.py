from django.urls import path

from apps.notifications.views import NotificationListView, NotificationReadView

urlpatterns = [
    path("notifications", NotificationListView.as_view(), name="notifications-list"),
    path("notifications/read", NotificationReadView.as_view(), name="notifications-read-all"),
    path("notifications/<int:pk>/read", NotificationReadView.as_view(), name="notifications-read"),
]
