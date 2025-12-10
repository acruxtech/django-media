import os

from core.processors.base import FormatsMediaProcessorFile


class FormatsMediaProcessorPDF(FormatsMediaProcessorFile):
    formats = [
        'file',
    ]
    file_format = "PDF"
    file_extension = '.pdf'
    metadata = {}
    signature = b'%PDF-'
    content_type = "file/pdf"
    converted_bucket = os.environ.get('S3_PRIVATE_BUCKET')


class FormatsMediaProcessorXlsx(FormatsMediaProcessorFile):
    formats = [
        'file',
    ]
    file_format = "xlsx"
    file_extension = '.xlsx'
    metadata = {}
    signature = b'PK\x03\x04'
    content_type = "file/xlsx"
    converted_bucket = os.environ.get('S3_PRIVATE_BUCKET')


class FormatsMediaProcessorDocx(FormatsMediaProcessorFile):
    formats = [
        'file',
    ]
    file_format = "docx"
    file_extension = '.docx'
    metadata = {}
    signature = b'PK\x03\x04'
    content_type = "file/docx"
    converted_bucket = os.environ.get('S3_PRIVATE_BUCKET')


class FormatsMediaProcessorPng(FormatsMediaProcessorFile):
    formats = [
        'file',
    ]
    file_format = "png"
    file_extension = '.png'
    metadata = {}
    signature = b'\x89PNG\r\n\x1a\n'
    content_type = "file/png"
    converted_bucket = os.environ.get('S3_PRIVATE_BUCKET')


class FormatsMediaProcessorJpeg(FormatsMediaProcessorFile):
    formats = [
        'file',
    ]
    file_format = "jpeg"
    file_extension = '.jpeg'
    metadata = {}
    signature = b'\xFF\xD8\xFF'
    content_type = "file/jpeg"
    converted_bucket = os.environ.get('S3_PRIVATE_BUCKET')
