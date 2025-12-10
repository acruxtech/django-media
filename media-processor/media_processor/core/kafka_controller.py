from confluent_kafka import Consumer, Producer
from confluent_kafka.admin import AdminClient, NewTopic
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer

from settings import settings


class KafkaController:
    kafka_host = None
    kafka_port = None
    kafka_topic = None

    def _get_kafka_host(self):
        if self.kafka_host is not None:
            return self.kafka_host
        return settings.kafka.host

    def _get_kafka_port(self):
        if self.kafka_port is not None:
            return self.kafka_port
        return settings.kafka.port

    def _get_kafka_topic(self):
        if self.kafka_topic is not None:
            return self.kafka_topic
        return settings.kafka.input_topic

    def _get_bootstrap_servers(self):
        return f"{self._get_kafka_host()}:{self._get_kafka_port()}"

    def _get_config(self):
        return {
            "bootstrap.servers": self._get_bootstrap_servers(),
        }

    def get_or_create_topic(self, topic_name, partitions=1, replication=1):
        admin = AdminClient(self._get_config())

        existing_topics = admin.list_topics(timeout=10).topics
        if topic_name in existing_topics:
            return topic_name

        new_topic = NewTopic(
            topic_name,
            num_partitions=partitions,
            replication_factor=replication,
            config={"retention.ms": "2592000000"}
        )

        fs = admin.create_topics([new_topic])

        for _, future in fs.items():
            future.result(timeout=10)

        return topic_name

    def init_producer(self):
        return Producer(self._get_config())

    def init_consumer(self):
        consumer = Consumer({**self._get_config(), "group.id": 'media_processing'})
        consumer.subscribe([self._get_kafka_topic()])
        return consumer

    def init_async_producer(self):
        return AIOKafkaProducer(
            bootstrap_servers=self._get_bootstrap_servers(),
        )

    def init_async_consumer(self):
        consumer = AIOKafkaConsumer(
            bootstrap_servers=self._get_bootstrap_servers(),
            group_id="media_processing",
        )
        consumer.subscribe([self._get_kafka_topic()])
        return consumer
