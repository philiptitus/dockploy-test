from django.test import TestCase

from .models import Note


class ApiTests(TestCase):
    def test_index_lists_endpoints(self):
        response = self.client.get("/api/")
        self.assertIn("/api/health/", response.json()["endpoints"])

    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.json(), {"status": "ok"})

    def test_notes_lists_saved_notes(self):
        Note.objects.create(text="hello")
        response = self.client.get("/api/notes/")
        self.assertEqual(response.json()["notes"][0]["text"], "hello")

    def test_notes_search_and_limit(self):
        Note.objects.create(text="buy milk")
        Note.objects.create(text="Buy bread")
        Note.objects.create(text="call home")

        self.assertEqual(self.client.get("/api/notes/?q=buy").json()["count"], 2)
        self.assertEqual(self.client.get("/api/notes/?limit=1").json()["count"], 1)

    def test_notes_rejects_bad_limit(self):
        for limit in ("0", "51", "abc"):
            response = self.client.get(f"/api/notes/?limit={limit}")
            self.assertEqual(response.status_code, 400, limit)

    def test_note_detail(self):
        note = Note.objects.create(text="hello")
        self.assertEqual(self.client.get(f"/api/notes/{note.pk}/").json()["text"], "hello")
        self.assertEqual(self.client.get("/api/notes/999/").status_code, 404)

    def test_only_get_is_allowed(self):
        self.assertEqual(self.client.post("/api/notes/").status_code, 405)
