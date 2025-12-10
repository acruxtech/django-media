from rest_framework.exceptions import ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request

from media_django.loaders import Loader
from media_django.models import MediaStatus, Image


class GenericMediaMixin:
    media_loader = None
    media_model = None

    def _get_loader(self):
        loader = getattr(self, self.media_loader, None)
        assert loader is not None, f'{self.__class__.__name__}: media loader is not defined'
        assert issubclass(loader, Loader), f"{self.__class__.__name__}: media loader must be a subclass of Loader"
        return loader

    def _create_media_upload_meta(self, request: Request):
        loader = self._get_loader()()
        obj = self.get_object()
        media_obj, upload_data = loader.create_upload_meta(obj.id, media_object_kwargs={
            "uploaded_by_id": request.user.id,
        })
        return upload_data

    def _get_media_upload_meta(self, params):
        media_obj = get_object_or_404(self.media_model, pk=params.validated_data['media_id'])
        if media_obj.status == MediaStatus.UPLOADED:
            raise ValidationError('File already uploaded')
        loader = self._get_loader()()
        upload_data = loader.get_upload_meta(media_obj)
        return upload_data


class ImageMixin(GenericMediaMixin):
    media_loader = "image_loader"
    media_model = Image
