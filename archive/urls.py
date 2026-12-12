from django.urls import path
from . import views

app_name = "archive"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("register/", views.register, name="register"),
    path("archive/", views.FileListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("archive/add/", views.FileCreateView.as_view(), name="create"),
    path("archive/<slug:slug>/", views.FileDetailView.as_view(), name="detail"),
    path("archive/<slug:slug>/edit/", views.FileUpdateView.as_view(), name="edit"),
    path("archive/<slug:slug>/delete/", views.file_delete, name="delete"),
    path("folders/add/", views.folder_create, name="folder_create"),
    path("tags/add/", views.tag_create, name="tag_create"),
]
