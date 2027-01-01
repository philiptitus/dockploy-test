from django.urls import path

from . import views

urlpatterns = [
    path("", views.index),
    path("health/", views.health),
    path("notes/", views.notes),
    path("notes/<int:note_id>/", views.note_detail),
]
