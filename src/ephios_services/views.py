from django import forms
from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from dynamic_preferences.registries import global_preferences_registry

from ephios.extra.permissions import staff_required
from ephios_services.dynamic_preferences_registry import SECTION, SERVICES

NO_AUTOFILL = {"autocomplete": "off", "data-lpignore": "true", "data-1p-ignore": "true"}


def _key(pref):
    return f"{SECTION.name}__{pref}"


def _build_form(fields, prefs, data=None):
    form = forms.Form(data)
    for __, pref, label, is_secret, required in fields:
        existing = prefs.get(_key(pref), no_cache=True) or ""
        if is_secret:
            attrs = {**NO_AUTOFILL, "autocomplete": "new-password"}
            if existing:
                attrs["placeholder"] = _("Leave blank to keep existing value")
            form.fields[pref] = forms.CharField(
                label=label,
                required=required and not existing,
                widget=forms.PasswordInput(render_value=False, attrs=attrs),
            )
        elif pref.endswith("_url"):
            form.fields[pref] = forms.URLField(
                label=label,
                required=required,
                initial=existing,
                widget=forms.URLInput(attrs=NO_AUTOFILL),
            )
        else:
            form.fields[pref] = forms.CharField(
                label=label,
                required=required,
                initial=existing,
                widget=forms.TextInput(attrs=NO_AUTOFILL),
            )
    return form


@staff_required
def service_list(request):
    prefs = global_preferences_registry.manager()
    rows = []
    for slug, (title, description, fields) in SERVICES.items():
        values = {pref: prefs.get(_key(pref), no_cache=True) or "" for __, pref, *__ in fields}
        rows.append({
            "slug": slug,
            "title": title,
            "description": description,
            "configured": all(values[pref] for __, pref, __, __, req in fields if req),
            "has_values": any(values.values()),
        })
    return render(request, "services/service_list.html", {"service_rows": rows})


@staff_required
def service_edit(request, service):
    if service not in SERVICES:
        raise Http404
    title, description, fields = SERVICES[service]
    prefs = global_preferences_registry.manager()
    form = _build_form(fields, prefs, request.POST or None)
    if request.method == "POST" and form.is_valid():
        for __, pref, __, is_secret, __ in fields:
            value = form.cleaned_data[pref].strip()
            if value or not is_secret:
                prefs[_key(pref)] = value
        messages.success(request, _("{service} saved successfully.").format(service=title))
        return redirect("services:list")
    return render(
        request,
        "services/service_form.html",
        {"title": title, "description": description, "form": form},
    )


@staff_required
@require_POST
def service_remove(request, service):
    if service not in SERVICES:
        raise Http404
    title, __, fields = SERVICES[service]
    prefs = global_preferences_registry.manager()
    for __, pref, *__ in fields:
        prefs[_key(pref)] = ""
    messages.info(request, _("{service} configuration removed.").format(service=title))
    return redirect("services:list")
