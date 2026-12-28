from dataclasses import dataclass

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import DeleteView, FormView, TemplateView

from ephios.extra.mixins import StaffRequiredMixin
from ephios_services.forms import BarentsWatchForm, FormbricksForm, StatensVegvesenForm
from ephios_services.models import ExternalService


@dataclass(frozen=True)
class ServiceSpec:
    slug: str
    title: str
    description: str
    form_class: type


SERVICE_SPECS = [
    ServiceSpec(
        slug=ExternalService.Service.STATENS_VEGVESEN,
        title=_("Statens vegvesen (EU-kontroll)"),
        description=_("Automatic periodic vehicle inspection (EU-kontroll) deadline lookups."),
        form_class=StatensVegvesenForm,
    ),
    ServiceSpec(
        slug=ExternalService.Service.BARENTSWATCH_AIS,
        title=_("BarentsWatch AIS"),
        description=_("Live vessel AIS positions and ship stream for boat mode."),
        form_class=BarentsWatchForm,
    ),
    ServiceSpec(
        slug=ExternalService.Service.FORMBRICKS,
        title=_("Formbricks"),
        description=_("Self-hosted Formbricks API backend for in-app forms and responses."),
        form_class=FormbricksForm,
    ),
]
SERVICE_SPEC_BY_SLUG = {spec.slug: spec for spec in SERVICE_SPECS}


class ExternalServiceListView(StaffRequiredMixin, TemplateView):
    template_name = "services/service_list.html"

    def get_context_data(self, **kwargs):
        stored = {obj.service: obj for obj in ExternalService.objects.all()}
        rows = [
            {
                "spec": spec,
                "instance": stored.get(spec.slug),
                "configured": bool(stored.get(spec.slug) and stored[spec.slug].is_configured),
            }
            for spec in SERVICE_SPECS
        ]
        kwargs["service_rows"] = rows
        return super().get_context_data(**kwargs)


class ExternalServiceEditView(StaffRequiredMixin, FormView):
    template_name = "services/service_form.html"

    def dispatch(self, request, *args, **kwargs):
        slug = kwargs.get("service")
        if slug not in SERVICE_SPEC_BY_SLUG:
            raise Http404
        self.spec = SERVICE_SPEC_BY_SLUG[slug]
        self.object = ExternalService.objects.filter(service=slug).first()
        return super().dispatch(request, *args, **kwargs)

    def get_form_class(self):
        return self.spec.form_class

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = self.object or ExternalService(service=self.spec.slug)
        return kwargs

    def get_context_data(self, **kwargs):
        kwargs["spec"] = self.spec
        kwargs["configured"] = bool(self.object and self.object.is_configured)
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        instance = form.save(commit=False)
        instance.service = self.spec.slug
        instance.save()
        messages.success(
            self.request,
            _("{service} saved successfully.").format(service=self.spec.title),
        )
        return redirect("services:list")


class ExternalServiceDeleteView(StaffRequiredMixin, DeleteView):
    model = ExternalService
    template_name = "services/service_confirm_delete.html"

    def get_object(self, queryset=None):
        slug = self.kwargs.get("service")
        if slug not in SERVICE_SPEC_BY_SLUG:
            raise Http404
        return get_object_or_404(ExternalService, service=slug)

    def get_success_url(self):
        messages.info(
            self.request,
            _("{service} configuration removed.").format(service=self.object),
        )
        return reverse("services:list")
