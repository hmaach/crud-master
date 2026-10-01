import json
import os

import pika
import requests
from flask import Blueprint, Response, jsonify, request

gateway = Blueprint("gateway", __name__)

INVENTORY_URL = f"http://{os.environ['INVENTORY_IP']}:{os.environ['INVENTORY_PORT']}"
BILLING_FIELDS = ("user_id", "number_of_items", "total_amount")


@gateway.route("/api/movies", methods=["GET", "POST", "DELETE"])
@gateway.route("/api/movies/<path:subpath>", methods=["GET", "PUT", "DELETE"])
def proxy_inventory(subpath=None):
    """Forward the request to the Inventory API over HTTP and return its answer as is."""
    try:
        resp = requests.request(
            method=request.method,
            url=INVENTORY_URL + request.path,
            params=request.args,
            data=request.get_data(),
            headers={"Content-Type": request.content_type or "application/json"},
            timeout=10,
        )
    except requests.RequestException:
        return jsonify({"message": "Inventory API is unreachable"}), 502

    return Response(resp.content, resp.status_code, content_type=resp.headers.get("Content-Type"))


@gateway.post("/api/billing")
def post_billing():
    """Put the order on the RabbitMQ queue. The Billing API does not need to be running."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or any(field not in data for field in BILLING_FIELDS):
        return jsonify({"message": f"JSON body must contain {', '.join(BILLING_FIELDS)}"}), 400

    try:
        publish(json.dumps(data))
    except pika.exceptions.AMQPError:
        return jsonify({"message": "Message queue is unreachable"}), 503

    return jsonify({"message": "Message posted"}), 200


def publish(message):
    queue = os.environ["RABBITMQ_QUEUE"]
    params = pika.ConnectionParameters(
        host=os.environ["BILLING_IP"],
        port=int(os.environ.get("RABBITMQ_PORT", 5672)),
        credentials=pika.PlainCredentials(
            os.environ["RABBITMQ_USER"], os.environ["RABBITMQ_PASSWORD"]
        ),
    )
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.queue_declare(queue=queue, durable=True)
        # delivery_mode=2 makes the message survive a RabbitMQ restart.
        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=message,
            properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
        )
    finally:
        connection.close()
