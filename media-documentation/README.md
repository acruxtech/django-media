# Архитектура медиа-системы

Медиа-система является библиотекой, которая позволяет обеспечить асинхронную обработку медиафайлов с созданием бандлов и сохранением метаданных, надежное хранение в S3 и доставку результатов в реальном времени через WebSocket. Для работы требует Redis (кэширование состояний), Kafka (связь между модулями), S3 (хранение файлов) и Django с Channels.
Состоит из трех модулей: **media-upload-proxy** (для загрузки и валидации), **media-processor** (для обработки медиафайлов) и **media-django** (для генерации подписи и для конечной интеграции с Django в целях доставки результатов пользователю).

***Опишем в целом принцип работы бибиотеки (см. раздел [Цикл жизни медиафайла](##цикл-жизни-медиафайла)), затем более подробно осветим логику каждого из модулей  (см. раздел [Подробно о модулях](## Подробно о модулях))***

## Цикл жизни медиафайла

1) Первым шагом является получение клиентом подписи файла для загрузки через модуль media-django.
2) Затем, клиент должен выполнить загрузку файла через POST запрос в media-upload-proxy с файлом и полученной подписью.
Прокси валидирует подпись и файл, пишет исходный файл в raw бакет, публикует FileMetaData в Kafka.

> На S3 хранилище находится 3 бакета:
> 1. raw бакет - служит для первоначального хранения файла, после успешной обработки удаляется
> 2. public бакет - хранит обработанные файлы и бандлы, которые доступны **публично**
> 3. private бакет - хранит обработанные файлы, которые доступны только **после авторизации**

3) Клиент открывает вебсокет-подключение с media-django и подписывается на получение сообщений об изменении состояния обработки.
4) После загрузки на raw бакет media-processor обрабатывает файл в зависимости от его типа, загружает его (или его бандлы для изображений) в public или private бакет.
5) media-django по веб-сокет передает ответ пользователю.
6) В конце клиент отписывается от сообщений о статусе файла и может пользоваться полученным ключом для доступа к файлам.

## Подробно о модулях

1) **media-upload-proxy**
Является прослойкой между пользователем и S3 хранилищем во время загрузки файла на raw бакет. 
Выполняет несколько задач:
- обеспечивает безопасный доступ к хранилищу, путем сокрытия от пользователя названия S3 бакета (предотвращение DDoS-атак)
- проводит валидацию подписи и данных
- кеширует уникальные ключи файлов в Redis, что позволяет предотвращать дублирование загрузок

Модуль принимает входящие HTTP-запросы с файлами и presigned данными от клиентов (подпись получается в media-django), после чего проводит валидацию полученных данных. Сначала проверяется корректность presigned политики S3 (валидация подписи, сроки действия). Из политики извлекаются ключевые параметры такие как bucket name, object key и т.д. для последующей обработки. При обнаружении попытки повторной загрузки модуль генерирует исключение FileAlreadyUploadedError. После успешной валидации модуль выполняет прямую загрузку файла в S3 raw bucket, используя presigned данные для аутентификации. Загрузка происходит асинхронно с таймаутом, что обеспечивает возможность работу так же с большими файлами. По завершении загрузки система помечает файл как обработанный в Redis с TTL, соответствующим сроку действия presigned политики, и публикует метаданные файла в Kafka топик media_upload для дальнейшей обработки медиа-процессором. Модуль также выполняет маппинг S3 бакетов, заменяя входящие ключи плейсхолдеры на реальные имена бакетов.

**media-processor**
Основной компонент системы обработки медиа, который отвечает за операции с исходными загруженными файлами, в первую очередь для преобразования их в готовые к использованию бандлы. 
Модуль является Kafka консьюмером, постоянно отслеживающим входящие сообщения FileMetaData из топика media_upload. При получении события о новой загрузке система извлекает информацию о местоположении файла в S3 raw bucket и запускает процесс обработки. Обработка происходит в зависимости от типа файла и его расширения — для изображений формируются бандлы разных размеров. Все созданные артефакты сохраняются в соответствующие S3 бакеты. Исходный объект из raw бакета удаляется после успешной обработки. После завершения модуль формирует структурированный ответ MediaResults с информацией о созданных бандлах (ключи, бакеты, форматы, метаданные). В случае ошибок генерируется MediaResultsError. Оба типа результатов публикуются в соответствующие Kafka-топики для дальнейшей доставки клиентам через media-django.

**media-django** 
Является связующим звеном между системой обработки медиа и Django-приложениями, обеспечивая доставку результатов обработки клиентам через WebSocket.
Перед отправкой файла в media-upload-proxy клиент получает подпись в media-django, которую формирует Loader (создаётся запись в БД о медиа, генерируются S3‑ключ и presigned‑поля, задаётся TTL для авто‑очистки незавершённых загрузок).
После отправки клиентом запроса на media-upload-proxy, клиент так же открывает соединение с media-django. После загрузки файла media-django отмечает в базе данных, что файл загружен.
Клиент подписывется на группу Django Channels (группа - это объединение подписчиков на одно медиа в Django Channels; даёт адресную доставку событий по конкретному `media_id`/`content_type`). Модуль начинает отслеживать kafka топики и ожидает обновления статус обработки файла.
Система аутентифицирует пользователей, обеспечивая доступ к уведомлениям только авторизованным клиентам, которые имеют права на просмотр соответствующего контента. Формирование групп происходит по шаблону media_events.processing.{content_type}.{media_id}, что позволяет клиентам подписываться на уведомления о конкретных типах медиафайлов. При получении результата обработки модуль преобрзаует protobuf сообщения в JSON формат для вебсокета, куда включает статус обработки (processing, processed, error), информацию о файлах с их URL-адресами и метаданными. 


## Интерфейсы между модулями
- HTTP (клиент - media-django): запрос upload метаданных -> JSON с `media_id` и `upload_meta` (presigned POST)
- HTTP (клиент - upload-proxy): `POST /upload_to_s3` — multipart `file` + `presigned_data` -> `{"status":"success"}`
- Kafka (upload-proxy - processor): protobuf `FileMetaData{ key, bucket_name }`
- S3 (processor): читает raw файл по `bucket_name/key`, записывает артефакты. raw удаляется после успешной обработки.
- Kafka (processor - media-django): protobuf `MediaResults` | `MediaResultsError` (топики media_upload_success/media_upload_error)
- Channels (media-django - клиент): WebSocket JSON в группу `media_events.processing.{content_type}.{media_id}`


## Форматы данных

### Upload meta (клиент - media-django)
Пример ответа:
```json
{
  "media_id": "UUID",
  "upload_meta": {
    "url": "https://s3/...",
    "fields": {
      "key": "file_type/content_type/content_id/media_id/raw[.ext]",
      "policy": "...",
      "x-amz-...": "..."
    }
  }
}
```

### HTTP API (клиент - upload-proxy)
**Запрос**: `POST /upload_to_s3`
```http
Content-Type: multipart/form-data

file: [binary file data]
presigned_data: {
  "key": "file_type/content_type/content_id/media_id/media_type.ext",
  "x-amz-algorithm": "AWS4-HMAC-SHA256",
  "x-amz-credential": "access_key/date/region/s3/aws4_request",
  "x-amz-date": "20240101T120000Z",
  "x-amz-signature": "signature",
  "policy": "base64_encoded_policy"
}
```

**Ответ**:
```json
{"status": "success"}
```

### Kafka сообщения (upload-proxy - processor)
**Входное сообщение**: `FileMetaData`
```protobuf
message FileMetaData {
    string key = 1;
    string bucket_name = 2;
}
```

### Kafka сообщения (processor - media-django)
**Успешный результат**: `MediaResults`
```protobuf
message MediaKey {
  string key = 1;
  string bucket_name = 2;
  string file_type = 3;
  string content_type = 4;
  int32 content_id = 5;
  string media_id = 6;
  string media_type = 7;
  optional string media_extension = 8;
}

message MediaResultMeta {
  MediaKey meta = 1;
  map<string, string> format_keys = 2;
}

message MediaResults {
  repeated MediaResultMeta results = 1;
}
```

**Ошибка обработки**: `MediaResultsError`
```protobuf
message MediaResultErrorMeta{
  MediaKey meta = 1;
  string error_text = 2;
}

message MediaResultsError {
  repeated MediaResultErrorMeta results = 1;
}
```

### WebSocket (media-django - клиент)
```json
{
  "status": "processing|processed|error", 
  "group": "media_events.processing.{content_type}.{media_id}", 
  "artifacts": [
    {
      "format": "original|thumbnail|preview",
      "key": "processed_key",
      "bucket": "target_bucket",
      "url": "https://s3.endpoint/bucket/key"
    }
  ]
}
```

### Модели

#### Django (media_django/models.py)
```python
class MediaStatus(models.IntegerChoices):
    CREATED = 0, "created"
    UPLOADED = 1, "uploaded"
    PROCESSING_ERROR = 2, "processing_error"


class AbstractMediaBase(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    status = models.IntegerField(choices=MediaStatus.choices, default=MediaStatus.CREATED)
    uploaded_by = models.ForeignKey("user.User", on_delete=models.CASCADE)


class AbstractMedia(AbstractMediaBase):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    content_object_id = models.BigIntegerField()
    content_object = GenericForeignKey()


class File(AbstractMedia):
    file = models.FileField()
    base64 = models.TextField()


class Image(AbstractMedia):
    full = models.FileField()
    large = models.FileField()
    medium = models.FileField()
    small = models.FileField()
    extra_small = models.FileField()
    base64 = models.TextField()
```

#### Pydantic (media-upload-proxy/models/PresignedFields.py)
```python
class PresignedFields(BaseModel):
    key: str
    x_amz_algorithm: str
    x_amz_credential: str
    x_amz_date: str
    x_amz_signature: str
    policy: str
```

#### Protobuf (media-processor/proto/response.proto)
```proto
syntax = "proto3";

package media_response;

message MediaKey {
  string key = 1;
  string bucket_name = 2;
  string file_type = 3;
  string content_type = 4;
  int32 content_id = 5;
  string media_id = 6;
  string media_type = 7;
  optional string media_extension = 8;
}

message MediaResultMeta {
  MediaKey meta = 1;
  map<string, string> format_keys = 2;
}

message MediaResults {
  repeated MediaResultMeta results = 1;
}

message FileMetaData {
    string key = 1;
    string bucket_name = 2;
}

message MediaResultErrorMeta{
  MediaKey meta = 1;
  string error_text = 2;
}

message MediaResultsError {
  repeated MediaResultErrorMeta results = 1;
}
```
