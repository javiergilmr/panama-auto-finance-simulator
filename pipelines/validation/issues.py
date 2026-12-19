from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Issue:
    """A data quality finding. ERROR means the record or the run was affected."""

    severity: Literal["WARNING", "ERROR"]
    rule: str
    message: str
    slug: str | None = None
    field: str | None = None
    value: str | None = None

    @classmethod
    def warning(cls, rule: str, message: str, **kwargs: str | None) -> "Issue":
        return cls("WARNING", rule, message, **kwargs)

    @classmethod
    def error(cls, rule: str, message: str, **kwargs: str | None) -> "Issue":
        return cls("ERROR", rule, message, **kwargs)
