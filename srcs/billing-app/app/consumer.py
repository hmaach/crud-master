import json
import logging
import os

import pika

from .models import Order, Session, init_db

log = logging.getLogger("billing")


def parse_order(body):
    """Turn a queue message into an Order. Raises ValueError if it is invalid."""
    try:
        data = json.loads(body)
        return Order(
            user_id=int(data["user_id"]),
            number_of_items=int(data["number_of_items"]),
            total_amount=float(data["total_amount"]),
        )
    except (json.JSONDecodeError, TypeError, KeyError, ValueError) as error:
        raise ValueError(f"invalid message {body!r}: {error}")


def on_message(channel, method, properties, body):
    try:
        order = parse_order(body)
    except ValueError as error:
        # A broken message will never succeed, so drop it instead of retrying forever.
        log.warning("Rejected %s", error)
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return

    with Session() as session:
        session.add(order)
        session.commit()
        log.info("Saved order %s for user %s", order.id, order.user_id)

    # Only acknowledge once the order is safely in the database.
    channel.basic_ack(delivery_tag=method.delivery_tag)


def start_consumer():
    init_db()

    queue = os.environ["RABBITMQ_QUEUE"]
    params = pika.ConnectionParameters(
        host="localhost",
        port=int(os.environ.get("RABBITMQ_PORT", 5672)),
        credentials=pika.PlainCredentials(
            os.environ["RABBITMQ_USER"], os.environ["RABBITMQ_PASSWORD"]
        ),
        connection_attempts=10,
        retry_delay=3,
    )
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=queue, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=queue, on_message_callback=on_message)

    log.info("Waiting for messages on '%s'", queue)
    channel.start_consuming()
