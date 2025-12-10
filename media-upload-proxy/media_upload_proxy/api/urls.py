from django.urls import path
from media_upload_proxy.settings import settings
from media_upload_proxy.api.views import s3_upload_view


urlpatterns = [
    path(settings.app.upload_endpoint, s3_upload_view, name=settings.app.upload_endpoint_name),
]
