from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from common import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/live/", views.live),
    path("health/ready/", views.ready),
    path("api/v1/system/capabilities/", views.capabilities),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.organizations.urls")),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]
