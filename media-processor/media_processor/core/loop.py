import asyncio
import logging

from settings import settings 
from core.dispatcher import Dispatcher
from proto.convertion import pydantic_media_results_to_protobuf, python_exception_to_protobuf


logger = logging.getLogger("processing")


async def kafka_loop(controller):
    consumer = controller.init_async_consumer()
    producer = controller.init_async_producer()

    await consumer.start()
    await producer.start()
    while True:
        async for msg in consumer:
            try:
                logger.info("Incoming message from kafka topic, starting to process a file")
                response = Dispatcher.handle_event(msg)
                proto_object = pydantic_media_results_to_protobuf(response)
                await producer.send_and_wait(
                    topic=controller.get_or_create_topic(settings.kafka.success_topic),
                    value=proto_object.SerializeToString())

                logger.info("Successfully finished processing file")
            except Exception as e:
                logger.warning(f"Got an exception while trying to process incoming file: {str(e)}")
                proto_object = python_exception_to_protobuf(msg, e)
                await producer.send_and_wait(
                    topic=controller.get_or_create_topic(settings.kafka.error_topic),
                    value=proto_object.SerializeToString())


def start_kafka_loop(*args, **kwargs):
    asyncio.run(kafka_loop(*args, **kwargs))
