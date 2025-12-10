import urllib.parse

from core.types.models import MediaKey
from core.types.exceptions import IsFolder, NotMediaObject


def get_extension(media_type: str):
    splited = media_type.split(".")
    if len(splited) > 1:
        return splited[-1]
    else:
        return


def resolve_key(key: str, bucket_name: str):
    decoded_key = urllib.parse.unquote_plus(key)
    if decoded_key.endswith('/'):
        raise IsFolder(f'is a folder; key={decoded_key}')
    data = decoded_key.split("/")
    if len(data) != 5:
        raise NotMediaObject(f'invalid key struct; key={decoded_key}')

    return MediaKey(
        key=decoded_key,
        bucket_name=bucket_name,
        file_type=data[0],
        content_type=data[1],
        content_id=data[2],
        media_id=data[3],
        media_type=data[4],
        media_extension=get_extension(data[4]),
    )
