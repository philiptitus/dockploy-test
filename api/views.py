from django.db import connection
from django.http import JsonResponse

from .models import Note


def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


def notes(request):
    items = Note.objects.order_by("-created_at").values("id", "text", "created_at")[:50]
    return JsonResponse({"notes": list(items)})
