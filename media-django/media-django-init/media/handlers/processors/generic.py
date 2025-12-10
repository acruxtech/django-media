from django.utils import timezone
from advantage.drf.utils import get_object_or_none
from collections import defaultdict
from media.exceptions import MediaObjectNotExists
from hudds.celery import app


class MediaContentTypeRegistry:
    media_models = []
    media_content_mapping = defaultdict(list)
    content_media_mapping = defaultdict(list)
    media_mapping_cache = {}

    @classmethod
    def register(cls, content_model, media_model):
        if content_model is None:
            return
        if media_model is None:
            return
        cls.media_models.append(media_model)
        cls.media_content_mapping[media_model].append(content_model)
        cls.content_media_mapping[content_model].append(media_model)

    @classmethod
    def get_mapping(cls):
        print('getting media mapping')
        if cls.media_mapping_cache:
            return cls.media_mapping_cache
        from django.contrib.contenttypes.models import ContentType
        for media_model in cls.media_models:
            if media_model is None:   # FIXME
                continue
            ct_obj = ContentType.objects.get_for_model(media_model)
            mapping_key = f"{ct_obj.app_label}__{ct_obj.model}"
            cls.media_mapping_cache[mapping_key] = media_model
        return cls.media_mapping_cache


class MediaMetaMappingProxy:
    def __init__(self, meta):
        self.meta = meta
        self._media_obj = self.get_media_obj()

    def _get_media_id(self):
        return self.meta['media_id']

    def _get_media_mapping(self):
        return MediaContentTypeRegistry.get_mapping()

    def _get_media_cls(self):
        mapping = self._get_media_mapping()
        media_type = self.meta['file_type']
        media_cls = mapping.get(media_type)
        if not media_cls:
            raise KeyError(f'MediaMetaMappingProxy cant get media cls for media type: {media_type}')
        return media_cls

    @property
    def media_id(self):
        return self._get_media_id()

    @property
    def media_obj(self):
        return self._media_obj

    def get_media_obj(self):
        media_id = self._get_media_id()
        media_cls = self._get_media_cls()
        media_obj = get_object_or_none(media_cls, pk=media_id)
        if not media_obj:
            raise MediaObjectNotExists(str(media_id))
        return media_obj

    def revoke_deletion_task(self):
        app.control.revoke(str(self.media_obj.id), terminate=True)

    def update_media_obj_state(self, format_keys):
        self.revoke_deletion_task()
        self._media_obj.is_uploaded = True
        self._media_obj.uploaded_at = timezone.now()
        for field_name, field_value in format_keys.items():
            setattr(self._media_obj, field_name, field_value)
        self._media_obj.save()


class MediaHandlerProcessorGeneric:

    def __init__(self, event):
        self.event = event

    def _process_media_meta(self, media_meta, message):
        meta = media_meta['meta']
        meta_proxy = MediaMetaMappingProxy(meta)
        format_keys = media_meta['format_keys']
        meta_proxy.update_media_obj_state(format_keys)

    def _process_message(self, message):
        media_metas = message.get_media_meta()
        for media_meta in media_metas:
            self._process_media_meta(media_meta, message)

    def process_event(self):
        messages = self.event.get_messages()
        for message in messages:
            try:
                self._process_message(message)
            except MediaObjectNotExists:
                pass
            self.event.delete_message(message)

