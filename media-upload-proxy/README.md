## Media Upload Proxy

Django app для проксированной загрузки файлов в S3‑совместимое хранилище (AWS S3, Yandex Object Storage, MinIO). Подписанные поля генерируются доверенным сервисом, для работы прокси ключи не требуются.

### Требования
- Python 3.10+
- Redis и Kafka
- S3‑совместимое хранилище (AWS/Yandex/MinIO)

### Установка
```bash
python -m build     # билд библиотеки
python -m pip install dist/media_upload_proxy-0.1.0-py3-none-any.whl 
```

### Подключение к проекту Django

1) Подлюкчение приложения и его настройка:
```python
# settings.py
INSTALLED_APPS += ["media_upload_proxy"]

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

KAFKA_HOST = "localhost"
KAFKA_PORT = 9092
KAFKA_TOPIC = "media_upload"

S3_ENDPOINT = "storage.yandexcloud.net"  # или https://storage.yandexcloud.net
S3_PUBLIC_BUCKET = "media_public"
S3_PRIVATE_BUCKET = "media_private"

# без слеша
UPLOAD_ENDPOINT = "upload_to_s3"
UPLOAD_ENDPOINT_NAME = "upload-s3"
```

2) Подключение url:
```python
# urls.py
from django.urls import path, include

urlpatterns = [
    path("", include("media_upload_proxy.api.urls")),
]
```
