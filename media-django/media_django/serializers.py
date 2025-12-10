from django.db.models import TextChoices
from rest_framework import serializers
from media_django.models import Image, File


class ImageMetaGenericSerializer(serializers.Serializer):
    media_id = serializers.UUIDField()
    upload_meta = serializers.JSONField()


class ImageDetailGenericSerializer(serializers.Serializer):
    media_id = serializers.UUIDField()


class ImageGenericSerializer(serializers.ModelSerializer):
    class Meta:
        model = Image
        fields = '__all__'


class FileGenericSerializer(serializers.ModelSerializer):
    class Meta:
        model = File
        fields = '__all__'


class FileExtensionChoices(TextChoices):
    PDF = ".pdf", "PDF"
    png = ".png", "PNG"
    jpg = ".jpeg", "JPEG"
    docx = ".docx", "docx"
    xlsx = ".xlsx", "XLSX"


class FileExtensionSerializer(serializers.Serializer):
    file_type = serializers.ChoiceField(choices=FileExtensionChoices)
