from django.urls import path
from django.views.generic import TemplateView

from users.views import ProfileView, RegisterView
from . import views

app_name = "archive"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "register/done/",
        TemplateView.as_view(template_name="registration/register_done.html"),
        name="register_done",
    ),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("media/<path:filename>", views.file_download, name="download"),
    path("archive/", views.FileListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("archive/add/", views.FileCreateView.as_view(), name="create"),
    path("archive/<slug:slug>/", views.FileDetailView.as_view(), name="detail"),
    path("archive/<slug:slug>/edit/", views.FileUpdateView.as_view(), name="edit"),
    path("archive/<slug:slug>/delete/", views.file_delete, name="delete"),
    path("folders/add/", views.folder_create, name="folder_create"),
    path("tags/add/", views.tag_create, name="tag_create"),
]
