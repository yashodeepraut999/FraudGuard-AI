from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


def txid():
    return "TXN-" + uuid4().hex[:12].upper()


class Schema(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True, strict=True
    )


class Event(Schema):
    transaction_id: str = Field(default_factory=txid, pattern=r"^[A-Za-z0-9_-]{5,64}$")
    customer_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,50}$")
    merchant: str = Field(min_length=1, max_length=80, pattern=r"^[\w][\w .&'’-]*$")
    amount: float = Field(ge=0, le=10000000)
    seconds: float = Field(ge=0, le=1e10)
    values: list[Annotated[float, Field(ge=-1000, le=1000)]] = Field(
        min_length=28, max_length=28
    )

    @model_validator(mode="after")
    def cents(self):
        if self.amount != round(self.amount, 2):
            raise ValueError("Use at most two decimal places for amount")
        return self


class Policy(Schema):
    low: int = Field(default=30, ge=0, le=98)
    medium: int = Field(default=70, ge=1, le=99)

    @model_validator(mode="after")
    def ordered(self):
        if self.low >= self.medium:
            raise ValueError("Low cutoff must be below medium")
        return self


class Login(Schema):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class Feedback(Schema):
    fraud: bool


class Simulation(Schema):
    group: Literal["Low", "Medium", "High", "Mixed"] = "Mixed"
    count: int = Field(ge=1, le=50, default=1)
