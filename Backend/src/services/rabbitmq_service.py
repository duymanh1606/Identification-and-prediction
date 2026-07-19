import json
import os

import pika

COUNTING_QUEUE_NAME = "traffic_counting_queue"
PREDICTION_QUEUE_NAME = "traffic_prediction_queue"
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")


def get_rabbitmq_channel():
    """Create a RabbitMQ channel used by the backend orchestrator."""
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
    channel = connection.channel()
    channel.queue_declare(queue=COUNTING_QUEUE_NAME, durable=True)
    channel.queue_declare(queue=PREDICTION_QUEUE_NAME, durable=True)
    return connection, channel


def publish_task(task_id: str, storage_path: str):
    """Publish a video task to the counting model queue."""
    connection, channel = get_rabbitmq_channel()
    message = {
        "task_id": task_id,
        "storage_path": storage_path,
    }
    channel.basic_publish(
        exchange="",
        routing_key=COUNTING_QUEUE_NAME,
        body=json.dumps(message),
        properties=pika.BasicProperties(delivery_mode=2),
    )
    connection.close()


def publish_prediction_task(task_id: str, storage_path: str, time_series: list):
    """Publish counted traffic data to the prediction model queue.

    The future counting model should call this after it writes counted_data.
    """
    connection, channel = get_rabbitmq_channel()
    message = {
        "task_id": task_id,
        "storage_path": storage_path,
        "time_series": time_series,
    }
    channel.basic_publish(
        exchange="",
        routing_key=PREDICTION_QUEUE_NAME,
        body=json.dumps(message),
        properties=pika.BasicProperties(delivery_mode=2),
    )
    connection.close()
