from media.handlers.queue import HandlerQueueBase
from typing import TypeVar
import json


class SQSMessage:
    def __init__(self, message_id, body, event):
        self.message_id = message_id
        self._raw_body = json.loads(body)
        self.body = json.loads(self._raw_body['responsePayload']['Body'])
        self.event = event

    def get_media_meta(self):
        return self.body['results']


class SQSEvent:
    message_cls = SQSMessage

    def _get_message_cls(self):
        assert self.message_cls is not None
        return self.message_cls

    def __init__(self, data, queue):
        self.data = data
        self.queue = queue
        self.messages = set()
        self._create_messages()

    def _create_messages(self):
        messages = self.data.get('Messages')
        for message in messages:
            message_id = message['ReceiptHandle']
            body = message['Body']
            message_cls = self._get_message_cls()
            self.messages.add(
                message_cls(message_id, body, self)
            )

    def get_messages(self):
        return self.messages

    def delete_message(self, message):
        self.queue.delete_message(message.message_id)



sqs_response = TypeVar('sqs_response')


class SQSQueueGeneric(HandlerQueueBase):
    event_cls = SQSEvent
    sqs_client = None
    queue_url: str = None
    max_number_of_messages: int = 10
    visibility_timeout: int = 10
    wait_time_seconds: int = 20

    def get_sqs_client(self):
        assert self.sqs_client is not None
        return self.sqs_client

    def get_queue_url(self):
        assert self.queue_url is not None
        return self.queue_url

    def get_max_number_of_messages(self):
        assert self.max_number_of_messages is not None
        assert self.max_number_of_messages > 0
        assert self.max_number_of_messages <= 10
        return self.max_number_of_messages

    def get_visibility_timeout(self):
        assert self.visibility_timeout is not None
        assert self.visibility_timeout > 0
        assert self.visibility_timeout <= 20
        return self.visibility_timeout

    def get_wait_time_seconds(self):
        assert self.wait_time_seconds is not None
        assert self.wait_time_seconds > 0
        assert self.wait_time_seconds <= 20
        return self.wait_time_seconds

    def get_event_cls(self):
        assert self.event_cls is not None
        return self.event_cls

    def __init__(self):
        self.events = set()
        super().__init__()

    def get_event(self):
        while True:
            response: sqs_response = self.get_sqs_client().receive_message(
                QueueUrl=self.get_queue_url(),
                AttributeNames=[
                    'SentTimestamp'
                ],
                MaxNumberOfMessages=self.get_max_number_of_messages(),
                MessageAttributeNames=[
                    'All'
                ],
                VisibilityTimeout=self.get_visibility_timeout(),
                WaitTimeSeconds=self.get_wait_time_seconds()
            )
            messages = response.get('Messages')
            if not messages:
                continue
            event_cls = self.get_event_cls()
            event = event_cls(response, self)
            self.events.add(event)
            return event

    def delete_message(self, message_id):
        self.get_sqs_client().delete_message(
            QueueUrl=self.get_queue_url(),
            ReceiptHandle=message_id
        )

    def delete_event(self, event):
        self.events.remove(event)

