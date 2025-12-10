from rest_framework import serializers
from media.models import Image


class ImageMetaGenericSerializer(serializers.Serializer):
    media_id = serializers.UUIDField()
    upload_meta = serializers.JSONField()


class ImageDetailGenericSerializer(serializers.Serializer):
    media_id = serializers.UUIDField()


class ImageGenericSerializer(serializers.ModelSerializer):
    class Meta:
        model = Image
        fields = '__all__'


class ImageCountGenericSerializer(serializers.Serializer):
    count = serializers.IntegerField(default=1, min_value=1)

