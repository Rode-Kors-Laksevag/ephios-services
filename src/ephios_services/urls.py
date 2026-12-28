from django.urls import path

from ephios_services.views import (
    ExternalServiceDeleteView,
    ExternalServiceEditView,
    ExternalServiceListView,
)

app_name = "services"
urlpatterns = [
    path("services/", ExternalServiceListView.as_view(), name="list"),
    path("services/<slug:service>/", ExternalServiceEditView.as_view(), name="edit"),
    path("services/<slug:service>/delete/", ExternalServiceDeleteView.as_view(), name="delete"),
]
