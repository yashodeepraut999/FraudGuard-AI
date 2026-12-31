import logging

from confluent_kafka import Consumer, KafkaException
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, ValidationError

from backend.app.core.config import DEMO, KAFKA
from backend.app.database.session import Session, initialize
from backend.app.schemas.input import Event
from backend.app.services.transactions import save
from streaming.producer import DLQ, TOPIC, producer


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    event: Event
    label: bool | None = None


def process(blob):
    msg = Message.model_validate_json(blob)
    with Session() as s:
        try:
            save(
                s,
                [msg.event],
                "Kafka replay" if DEMO else "Kafka",
                "consumer",
                labels=[msg.label] if DEMO else None,
            )
        except HTTPException as e:
            if e.status_code != 409:
                raise
            return "duplicate"
    return "stored"


def run():
    initialize()
    p = producer()
    client = Consumer(
        {
            "bootstrap.servers": KAFKA,
            "broker.address.family": "v4",
            "group.id": "fraudguard-score-v1",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    client.subscribe([TOPIC])
    try:
        while True:
            msg = client.poll(1)
            if msg is None:
                continue
            if msg.error():
                raise KafkaException(msg.error())
            try:
                status = process(msg.value() or b"")
            except ValidationError:
                errors = []
                p.produce(
                    DLQ,
                    value=f"Invalid event at {msg.partition()}:{msg.offset()}",
                    on_delivery=lambda e, _: errors.append(e) if e else None,
                )
                if p.flush(10) or errors:
                    raise RuntimeError("DLQ unavailable")
                status = "rejected"
            client.commit(message=msg, asynchronous=False)
            logging.info(
                "%s partition=%s offset=%s", status, msg.partition(), msg.offset()
            )
    finally:
        client.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
