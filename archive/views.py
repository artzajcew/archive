from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView
from django.utils.dateparse import parse_date
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ArchiveFileForm, FolderForm, TagForm
from .mixins import DataMixin
from .models import ArchiveFile, Folder, Tag


class HomeView(TemplateView):
    template_name = "home.html"

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("archive:list")
        return super().get(request, *args, **kwargs)


def custom_404(request, exception):
    return render(request, "404.html", status=404)


def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            login(request, form.save())
            return redirect("archive:list")
    else:
        form = UserCreationForm()
    return render(request, "registration/register.html", {"form": form})


class OwnedFileMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class FileListView(OwnedFileMixin, DataMixin, ListView):
    model = ArchiveFile
    template_name = "archive/list.html"
    context_object_name = "files"
    title = "Мой архив"
    allow_empty = True
    ordering = ("-created_at", "-pk")
    sort_fields = {
        "oldest": ("created_at", "pk"),
        "title": ("title", "pk"),
    }

    def get_ordering(self):
        return self.sort_fields.get(self.request.GET.get("sort"), self.ordering)

    def get_queryset(self):
        files = super().get_queryset().select_related("folder").prefetch_related("tags")
        params = self.request.GET
        query = params.get("q", "").strip()
        if query:
            files = files.filter(Q(title__icontains=query) | Q(description__icontains=query))

        for param, field in (("folder", "folder_id"), ("tag", "tags__id")):
            value = params.get(param)
            if value:
                if not value.isascii() or not value.isdecimal() or len(value) > 19:
                    return files.none()
                files = files.filter(**{field: int(value)})

        for param, lookup in (
            ("date_from", "created_at__date__gte"),
            ("date_to", "created_at__date__lte"),
        ):
            value = params.get(param)
            if value:
                try:
                    date = parse_date(value)
                except ValueError:
                    date = None
                if date is None:
                    return files.none()
                files = files.filter(**{lookup: date})
        return files.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET
        context.update(
            file_rows=context["files"].annotate(
                owner_name=F("owner__username"),
                folder_name=F("folder__name"),
            ).values("id", "title", "owner_name", "folder_name"),
            folders=Folder.objects.filter(owner=self.request.user),
            tags=Tag.objects.filter(owner=self.request.user),
            query=params.get("q", "").strip(),
            folder_id=params.get("folder", ""),
            tag_id=params.get("tag", ""),
            date_from=params.get("date_from", ""),
            date_to=params.get("date_to", ""),
            sort=params.get("sort", ""),
        )
        return context


@login_required
def statistics(request):
    files = ArchiveFile.objects.filter(owner=request.user)
    context = {
        "files_count": files.count(),
        "folders_count": Folder.objects.filter(owner=request.user).count(),
        "tags_count": Tag.objects.filter(owner=request.user).count(),
        "unfiled_count": files.filter(folder__isnull=True).count(),
        "tagged_count": files.filter(tags__isnull=False).distinct().count(),
    }
    return render(request, "archive/statistics.html", context)


class FileDetailView(OwnedFileMixin, DetailView):
    model = ArchiveFile
    template_name = "archive/detail.html"
    context_object_name = "item"

    def get_queryset(self):
        return super().get_queryset().select_related("folder").prefetch_related("tags")


class FileFormMixin(DataMixin):
    model = ArchiveFile
    form_class = ArchiveFileForm
    template_name = "archive/form.html"

    def get_form(self):
        form = super().get_form()
        form.fields["folder"].queryset = Folder.objects.filter(owner=self.request.user)
        form.fields["tags"].queryset = Tag.objects.filter(owner=self.request.user)
        return form


class FileCreateView(LoginRequiredMixin, FileFormMixin, CreateView):
    title = "Добавить файл"
    success_url = reverse_lazy("archive:list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Файл добавлен в архив.")
        return response


class FileUpdateView(OwnedFileMixin, FileFormMixin, UpdateView):
    title = "Изменить файл"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Изменения сохранены.")
        return response


@login_required
@require_POST
def file_delete(request, slug):
    item = get_object_or_404(ArchiveFile, slug=slug, owner=request.user)
    item.delete()
    messages.success(request, "Файл удалён.")
    return redirect("archive:list")


@login_required
def folder_create(request):
    form = FolderForm(request.POST or None)
    if form.is_valid():
        folder = form.save(commit=False)
        folder.owner = request.user
        folder.save()
        return redirect("archive:create")
    return render(request, "archive/form.html", {"form": form, "title": "Новая папка"})


@login_required
def tag_create(request):
    form = TagForm(request.POST or None)
    if form.is_valid():
        tag = form.save(commit=False)
        tag.owner = request.user
        tag.save()
        return redirect("archive:create")
    return render(request, "archive/form.html", {"form": form, "title": "Новый тег"})
