from django.urls import path

from ephios_services.views import service_edit, service_list, service_remove

app_name = "services"
urlpatterns = [
    path("services/", service_list, name="list"),
    path("services/<slug:service>/", service_edit, name="edit"),
    path("services/<slug:service>/remove/", service_remove, name="remove"),
]
