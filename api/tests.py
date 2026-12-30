from django.test import TestCase

from .models import Note


class ApiTests(TestCase):
    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.json(), {"status": "ok"})

    def test_notes_lists_saved_notes(self):
        Note.objects.create(text="hello")
        response = self.client.get("/api/notes/")
        self.assertEqual(response.json()["notes"][0]["text"], "hello")
