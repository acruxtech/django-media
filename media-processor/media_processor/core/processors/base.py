import logging
from io import BytesIO
from base64 import b64encode

import boto3
from PIL import Image

from settings import settings


logger = logging.getLogger("media-processing")


class MediaProcessorBase:

    s3_client = boto3.client(
        "s3",
        endpoint_url=settings.s3.endpoint,
        aws_access_key_id=settings.s3.access_key,
        aws_secret_access_key=settings.s3.secret_key,
        region_name="ru-central1",
    )
    converted_bucket = None
    content_type = None


    def get_content_type(self):
        assert self.content_type is not None
        assert isinstance(self.content_type, str)
        return self.content_type


    def get_converted_media_bucket_name(self):
        assert self.converted_bucket is not None
        assert isinstance(self.converted_bucket, str)
        logger.info("3")
        return self.converted_bucket


    def __init__(self, media_meta):
        self.media_meta = media_meta
        self.raw_bucket_name = self.media_meta.bucket_name
        self.raw_key = self.media_meta.key
        self._raw_object_bytes = None


    def load_raw_object_bytes(self):
        response = self.s3_client.get_object(Bucket=self.raw_bucket_name, Key=self.raw_key)
        file_content = response['Body'].read()
        return BytesIO(file_content)


    @property
    def raw_object_bytes(self):
        if self._raw_object_bytes is None:
            self._raw_object_bytes = self.load_raw_object_bytes()
        return self._raw_object_bytes


    def get_image(self):
        image_obj = Image.open(self.raw_object_bytes)
        return image_obj


    def delete_from_s3(self):
        self.s3_client.delete_object(Bucket=self.raw_bucket_name, Key=self.raw_key)


    def get_upload_key(self, type_name, extension='.webp'):
        return "/".join([
            self.media_meta.file_type,
            self.media_meta.content_type,
            str(self.media_meta.content_id),
            str(self.media_meta.media_id),
            type_name + extension,
        ])


    def upload_to_s3(self, bucket_name, bytes, key, metadata):
        self.s3_client.put_object(
            Body=bytes.getvalue(),
            Bucket=bucket_name,
            Key=key,
            Metadata=metadata,
            ContentType=self.get_content_type(),
        )


    def convert_image(self, img_raw, format_: str, size=None):
        bytes_io = BytesIO()
        img = img_raw
        if size:
            img.thumbnail(size)
        img.save(bytes_io, format=format_)
        return bytes_io


class FormatsMediaProcessorGeneric(MediaProcessorBase):

    formats = None
    extra_formats = None
    file_format = None
    file_extension = None
    metadata = None

    def __init__(self, *args, **kwargs):
        self.image_obj = None
        self.out = {}
        super().__init__(*args, **kwargs)
        
        if self.formats is None:
            raise ValueError(f"{self.__class__.__name__}: formats must be set")
        if not isinstance(self.formats, dict):
            raise TypeError(f"{self.__class__.__name__}: formats must be dict")
            
        if self.extra_formats is None:
            raise ValueError(f"{self.__class__.__name__}: extra_formats must be set")
        if not isinstance(self.extra_formats, dict):
            raise TypeError(f"{self.__class__.__name__}: extra_formats must be dict")
            
        if self.file_format is None:
            raise ValueError(f"{self.__class__.__name__}: file_format must be set")
        if not isinstance(self.file_format, str):
            raise TypeError(f"{self.__class__.__name__}: file_format must be str")
            
        if self.file_extension is None:
            raise ValueError(f"{self.__class__.__name__}: file_extension must be set")
        if not isinstance(self.file_extension, str):
            raise TypeError(f"{self.__class__.__name__}: file_extension must be str")
            
        if self.metadata is None:
            raise ValueError(f"{self.__class__.__name__}: metadata must be set")
        if not isinstance(self.metadata, dict):
            raise TypeError(f"{self.__class__.__name__}: metadata must be dict")
            
        if self.converted_bucket is None:
            raise ValueError(f"{self.__class__.__name__}: converted_bucket must be set")
        if not isinstance(self.converted_bucket, str):
            raise TypeError(f"{self.__class__.__name__}: converted_bucket must be str")
            
        if self.content_type is None:
            raise ValueError(f"{self.__class__.__name__}: content_type must be set")
        if not isinstance(self.content_type, str):
            raise TypeError(f"{self.__class__.__name__}: content_type must be str")

    def get_formats(self):
        return self.formats

    def get_extra_formats(self):
        return self.extra_formats

    def get_file_format(self):
        return self.file_format

    def get_file_extension(self):
        return self.file_extension

    def get_metadata(self):
        return self.metadata

    def convert_then_upload(self, format_name, size):
        converted_obj = self.convert_image(self.image_obj, self.get_file_format(), size)

        upload_key = self.get_upload_key(format_name, self.get_file_extension())
        self.out[format_name] = upload_key
        self.upload_to_s3(
            bucket_name=self.get_converted_media_bucket_name(),
            bytes=converted_obj,
            key=upload_key,
            metadata=self.get_metadata(),
        )

    def make_base64(self):
        converted_obj = self.convert_image(self.image_obj, self.get_file_format(), (30, 30))  # FIXME delete hardcode
        image = (
            f'data:{self.content_type};base64,'
            f'{b64encode(converted_obj.getvalue()).decode("utf-8")}'
        )
        return image

    def process_extra_formats(self, format_name: str, method_name: str):
        self.out[format_name] = getattr(self, method_name)()

    def process(self):
        self.image_obj = self.get_image()
        for format_name, size in self.get_formats().items():
            self.convert_then_upload(format_name, size)
        for format_name, method_name in self.get_extra_formats().items():
            self.process_extra_formats(format_name, method_name)
        self.delete_from_s3()
        return self.out


class FormatsMediaProcessorFile(MediaProcessorBase):
    formats = None
    file_format = None
    file_extension = None
    metadata = None
    signature = None

    def __init__(self, *args, **kwargs):
        self.file_obj = None
        self.out = {}
        super().__init__(*args, **kwargs)
        
        if self.formats is None:
            raise ValueError(f"{self.__class__.__name__}: formats must be set")
        if not isinstance(self.formats, list):
            raise TypeError(f"{self.__class__.__name__}: formats must be list")
            
        if self.file_format is None:
            raise ValueError(f"{self.__class__.__name__}: file_format must be set")
        if not isinstance(self.file_format, str):
            raise TypeError(f"{self.__class__.__name__}: file_format must be str")
            
        if self.file_extension is None:
            raise ValueError(f"{self.__class__.__name__}: file_extension must be set")
        if not isinstance(self.file_extension, str):
            raise TypeError(f"{self.__class__.__name__}: file_extension must be str")
            
        if self.metadata is None:
            raise ValueError(f"{self.__class__.__name__}: metadata must be set")
        if not isinstance(self.metadata, dict):
            raise TypeError(f"{self.__class__.__name__}: metadata must be dict")
            
        if self.signature is None:
            raise ValueError(f"{self.__class__.__name__}: signature must be set")
        if not isinstance(self.signature, bytes):
            raise TypeError(f"{self.__class__.__name__}: signature must be bytes")
            
        if self.converted_bucket is None:
            raise ValueError(f"{self.__class__.__name__}: converted_bucket must be set")
        if not isinstance(self.converted_bucket, str):
            raise TypeError(f"{self.__class__.__name__}: converted_bucket must be str")
            
        if self.content_type is None:
            raise ValueError(f"{self.__class__.__name__}: content_type must be set")
        if not isinstance(self.content_type, str):
            raise TypeError(f"{self.__class__.__name__}: content_type must be str")

    def get_formats(self):
        return self.formats

    def get_file_format(self):
        return self.file_format

    def get_file_extension(self):
        return self.file_extension

    def get_metadata(self):
        return self.metadata

    def get_signature(self):
        return self.signature

    def validate_file_type(self):
        signature = self.get_signature()
        header = self.raw_object_bytes.read(32)
        if not header.startswith(signature):
            raise ValueError("Unknown file extension, signature mismatch")

    def upload(self, format_name: str):
        upload_key = self.get_upload_key(format_name, self.get_file_extension())
        self.out[format_name] = upload_key
        self.upload_to_s3(
            bucket_name=self.get_converted_media_bucket_name(),
            bytes=self.file_obj,
            key=upload_key,
            metadata=self.get_metadata(),
        )

    def process(self):
        self.file_obj = self.raw_object_bytes
        self.validate_file_type()
        for format_name in self.get_formats():
            self.upload(format_name)
        self.delete_from_s3()
        return self.out
