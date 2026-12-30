from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.notifications.services import serialize
from apps.tenancy.access import IsTenantViewer


class NotificationListView(APIView):
    """HOME-06. The bell: own notifications only, newest first."""

    permission_classes = [IsAuthenticated, IsTenantViewer]

    def get(self, request):
        mine = Notification.objects.filter(user_id=request.user.id)
        unread = mine.filter(read_at__isnull=True).count()
        return Response({"unread": unread, "results": [serialize(n) for n in mine[:50]]})


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated, IsTenantViewer]

    def post(self, request, pk=None):
        mine = Notification.objects.filter(user_id=request.user.id, read_at__isnull=True)
        if pk is not None:
            mine = mine.filter(pk=pk)
        mine.update(read_at=timezone.now())
        return Response({"ok": True})
