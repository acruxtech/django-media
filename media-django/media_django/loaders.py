from abc import ABC, abstractmethod

from django.contrib.contenttypes.models import ContentType
from django.db.models import Model as DjangoModel
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from media_processor import MediaContentTypeRegistry
from django.shortcuts import get_object_or_404
from datetime import timedelta
from typing import Iterable

from media_django.mapper import S3MetaMapper
from media_django.models import AbstractMedia
from media_django.tasks import delete_blank_media_obj
from collections import defaultdict


class LoaderBase(ABC):
    _registry = defaultdict(dict)
    content_model: DjangoModel = None
    media_model: AbstractMedia = None
    permissions = []  # must be list[*instances] not list[*cls]
    bucket_name = None
    s3_client = None
    upload_timeout: timedelta = None
    default_raw_media_type = 'raw'
    default_raw_media_extension = ''
    _content_model__content_type_ = None

    def __init_subclass__(cls, **kwargs):
        if not kwargs.get('is_generic'):
            MediaContentTypeRegistry.register(cls.content_model, cls.media_model)

    @classmethod
    @property
    def _content_model__content_type(cls):
        if not cls._content_model__content_type_:
            content_model = cls.get_content_model()
            cls._content_model__content_type_ = ContentType.objects.get_for_model(content_model)
        return cls._content_model__content_type_

    @classmethod
    def get_file_type(cls):
        media_model_ct = ContentType.objects.get_for_model(cls.get_media_model())
        return f"{media_model_ct.app_label}__{media_model_ct.model}"

    @classmethod
    def get_content_model(cls):
        assert cls.content_model is not None, (f"{cls.__class__.__name__}: `content_model` field must not be None, "
                                               f"or override `get_content_model` method")
        return cls.content_model

    @classmethod
    def get_media_model(cls):
        assert cls.media_model is not None, (f"{cls.__class__.__name__}: `media_model` field must not be None, "
                                             f"or override `get_media_model` method")
        return cls.media_model

    def get_permissions(self):
        assert isinstance(self.permissions,
                          Iterable), f"{self.__class__.__name__}: `permissions` field must be iterable"
        return self.permissions

    def get_bucket_name(self):
        assert self.bucket_name is not None, (f"{self.__class__.__name__}: `bucket_name` field must not be None, "
                                              f"or override `get_bucket_name` method")
        assert isinstance(self.bucket_name, str), f"{self.__class__.__name__}: `bucket_name` must be a string"
        return self.bucket_name

    def get_s3_client(self):
        assert self.s3_client is not None, (f"{self.__class__.__name__}: `s3_client` field must not be None, "
                                            f"or override `get_s3_client` method")
        return self.s3_client

    def get_upload_timeout(self):
        assert self.upload_timeout is not None, (f"{self.__class__.__name__}: `upload_timeout` field must not be None, "
                                                 f"or override `get_upload_timeout` method")
        assert isinstance(self.upload_timeout,
                          timedelta), f"{self.__class__.__name__}: `upload_timeout` must be a timedelta"
        return self.upload_timeout

    def get_content_object__content_type_upload_key(self):
        return f"{self._content_model__content_type.app_label}__{self._content_model__content_type.model}"

    def get_upload_key(self, content_obj, media_obj):
        return '/'.join([
            self.get_file_type(),
            self.get_content_object__content_type_upload_key(),
            str(content_obj.id),
            str(media_obj.id),
            self.default_raw_media_type + self.default_raw_media_extension
        ])

    def check_permissions(self, content_obj, media_object_kwargs):
        for permission in self.get_permissions():
            permission.has_permission(content_obj, media_object_kwargs)

    def create_media_object(self, content_obj, media_object_kwargs):
        content_type_obj = ContentType.objects.get_for_model(self.get_content_model())
        kwargs = {
            "content_type": content_type_obj,
            "content_object_id": content_obj.id
        }
        if media_object_kwargs:
            kwargs.update(media_object_kwargs)
        media_obj = self.get_media_model().objects.create(**kwargs)
        return media_obj

    def generate_upload_data(self, media_obj, upload_meta):
        return {
            'media_id': media_obj.id,
            'upload_meta': upload_meta,
        }

    @abstractmethod
    def generate_upload_meta(self, content_obj, media_object_kwargs):
        pass

    def create_upload_meta(self, object_id: int, media_object_kwargs: dict = None):
        """
        Args:
            object_id: content object id
            media_object_kwargs: kwargs for that passed to create in media_object

        Returns:
            (media_obj, upload_data)
        """
        content_model = self.get_content_model()
        content_obj = get_object_or_404(content_model, pk=object_id)
        self.check_permissions(content_obj, media_object_kwargs)
        media_obj, upload_data = self.generate_upload_meta(content_obj, media_object_kwargs)
        content_obj_content_type = ContentType.objects.get_for_model(self.get_media_model())
        content_model_content_type = ContentType.objects.get_for_model(content_model)
        delete_blank_media_obj.apply_async(
            args=[content_obj_content_type.id, media_obj.id, content_model_content_type.id],
            countdown=self.get_upload_timeout().seconds,
            task_id=str(media_obj.id),
        )
        return media_obj, upload_data


class Loader(LoaderBase, is_generic=True):

    def secure_upload_meta(self, upload_meta):
        mapper = S3MetaMapper(upload_meta)
        return mapper.process()

    def generate_presigned_url(self, key, media_obj: AbstractMedia):
        expires_in = self.get_upload_timeout() - (timezone.now() - media_obj.created_at) - timedelta(seconds=10)
        if expires_in.days < 0:
            media_obj.delete()
            raise ValidationError('Upload Expired')
        return self.get_s3_client().generate_presigned_post(
            self.get_bucket_name(),
            key,
            ExpiresIn=expires_in.seconds,
        )

    def generate_upload_meta(self, content_obj, media_object_kwargs):
        media_obj = self.create_media_object(content_obj, media_object_kwargs)
        key = self.get_upload_key(content_obj, media_obj)
        s3_data = self.generate_presigned_url(key, media_obj)
        upload_data = self.generate_upload_data(media_obj, s3_data)
        upload_data = self.secure_upload_meta(upload_data)
        return media_obj, upload_data

    def get_upload_meta(self, media_obj: AbstractMedia):
        key = self.get_upload_key(media_obj.content_object, media_obj)
        s3_data = self.generate_presigned_url(key, media_obj)
        upload_data = self.generate_upload_data(media_obj, s3_data)
        return upload_data


class FileLoader(Loader):
    def create_upload_meta(self, object_id: int, media_object_kwargs: dict = None, media_extension: str = None):
        if media_extension:
            self.default_raw_media_extension = media_extension
        return super().create_upload_meta(object_id, media_object_kwargs)
