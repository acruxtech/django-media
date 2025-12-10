from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request

from advantage.drf.decorators import smart_action
from advantage.drf.viewsets import SmartGenericViewSet
from media.serializers import ImageCountGenericSerializer, ImageMetaGenericSerializer, \
    ImageDetailGenericSerializer


class UploadMediaGeneric(SmartGenericViewSet):
    media_loader = None

    def get_media_loader(self):
        assert self.media_loader is not None
        return self.media_loader

    def get_media_model(self):
        loader = self.get_media_loader()
        media_model = loader.media_model
        assert media_model is not None
        return media_model

    @smart_action(methods=['POST'], detail=True)
    def create_image_upload_meta(self,
                                 request: Request,
                                 pk: int,
                                 params: ImageCountGenericSerializer) -> list[ImageMetaGenericSerializer]:
        obj = self.get_object()
        if obj.published:
            raise ValidationError('Cannot create upload - advertisement is published')
        loader = self.get_media_loader()
        uploads_count = params.validated_data['count']
        upload_list = [loader.create_upload_meta(obj.id)[1] for i in range(uploads_count)]
        return upload_list

    @smart_action(methods=['GET'], detail=False)
    def get_image_upload_meta(self,
                              request: Request,
                              params: ImageDetailGenericSerializer) -> ImageMetaGenericSerializer:
        media_obj = get_object_or_404(self.get_media_model(), pk=params.validated_data['media_id'])
        if not self.get_queryset().contains(media_obj.content_object):
            raise ValidationError('content_object of media model mismatch user queryset')
        if media_obj.is_uploaded:
            raise ValidationError('Already uploaded')
        loader = self.get_media_loader()
        upload_data = loader.get_upload_meta(media_obj)
        return upload_data


# TODO set image mixin
