from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import Note

NOTE_FIELDS = ("id", "text", "created_at")
MAX_NOTES = 50


@require_GET
def index(request):
    return JsonResponse(
        {
            "endpoints": [
                "/api/health/",
                "/api/notes/?q=<search>&limit=<1-50>",
                "/api/notes/<id>/",
            ]
        }
    )


@require_GET
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


@require_GET
def notes(request):
    try:
        limit = int(request.GET.get("limit", MAX_NOTES))
    except ValueError:
        limit = 0
    if not 1 <= limit <= MAX_NOTES:
        return JsonResponse({"error": f"limit must be a number from 1 to {MAX_NOTES}"}, status=400)

    items = Note.objects.order_by("-created_at", "-id")
    query = request.GET.get("q", "").strip()
    if query:
        items = items.filter(text__icontains=query)

    results = list(items.values(*NOTE_FIELDS)[:limit])
    return JsonResponse({"count": len(results), "notes": results})


@require_GET
def note_detail(request, note_id):
    note = Note.objects.filter(pk=note_id).values(*NOTE_FIELDS).first()
    if note is None:
        return JsonResponse({"error": "note not found"}, status=404)
    return JsonResponse(note)
