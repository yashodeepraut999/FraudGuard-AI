import argparse
import json
import time
from functools import lru_cache

from confluent_kafka import KafkaError, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic

from backend.app.core.config import DEMO, KAFKA
from streaming.simulator import sample

TOPIC = "fraudguard.transactions"
DLQ = TOPIC + ".rejected"


def topics():
    client = AdminClient({"bootstrap.servers": KAFKA, "broker.address.family": "v4"})
    for future in client.create_topics(
        [NewTopic(t, num_partitions=3, replication_factor=1) for t in [TOPIC, DLQ]],
        request_timeout=10,
    ).values():
        try:
            future.result()
        except KafkaException as e:
            if e.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
                raise


@lru_cache
def producer():
    if not KAFKA:
        raise RuntimeError("Set KAFKA_BOOTSTRAP")
    topics()
    return Producer(
        {
            "bootstrap.servers": KAFKA,
            "broker.address.family": "v4",
            "enable.idempotence": True,
            "message.timeout.ms": 8000,
        }
    )


def publish(records):
    p = producer()
    errors = []

    def delivered(err, msg):
        if err:
            errors.append(err)

    for key, payload in records:
        p.produce(TOPIC, key=key, value=json.dumps(payload), on_delivery=delivered)
    if p.flush(10) or errors:
        raise RuntimeError("Kafka delivery failed")


def send(pairs):
    publish(
        [
            (event.transaction_id, dict(event=event.model_dump(), label=label))
            for event, label in pairs
        ]
    )


if __name__ == "__main__":
    if not DEMO:
        raise RuntimeError("Replay disabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--interval", type=float, default=1)
    args = parser.parse_args()
    for i in range(args.count):
        pair = sample()
        send([pair])
        print(pair[0].transaction_id, flush=True)
        time.sleep(args.interval)
