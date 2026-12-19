from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# Exact Decimal internally; a plain JSON number on the wire (safe: at most 2-4 decimals).
JsonDecimal = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]

MAX_PRICE = Decimal("1000000")
PriceIn = Annotated[Decimal, Field(gt=0, le=MAX_PRICE, decimal_places=2)]
AmountIn = Annotated[Decimal, Field(ge=0, le=MAX_PRICE, decimal_places=2)]
RateIn = Annotated[Decimal, Field(ge=0, le=100, decimal_places=4)]
Term = Literal[12, 24, 36, 48, 60, 72, 84, 96]


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
