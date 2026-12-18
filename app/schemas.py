from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator

class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: StrictStr = Field(min_length=1)
    document_id: StrictStr = Field(min_length=1)
    revision: StrictInt = Field(gt=0)
    operation: Literal["upsert", "withdraw"]
    supplier: StrictStr | None = None
    visibility: Literal["operations", "finance"] | None = None
    excerpt: StrictStr | None = None

    @model_validator(mode="after")
    def validate_operation_fields(self):
        if self.operation == "upsert":
            if self.supplier is None or not self.supplier.strip():
                raise ValueError("supplier is required for upsert")
            if self.visibility is None:
                raise ValueError("visibility is required for upsert")
            if self.excerpt is None or not self.excerpt.strip():
                raise ValueError("excerpt is required for upsert")
        else:
            if any(k in self.model_fields_set for k in ("supplier", "visibility", "excerpt")):
                raise ValueError("withdraw must omit supplier, visibility and excerpt")
        return self

class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier: StrictStr = Field(min_length=1)
    question: StrictStr = Field(min_length=1)

    @model_validator(mode="after")
    def validate_answer_request(self):
        if not self.supplier.strip():
            raise ValueError("supplier cannot be empty")

        if not self.question.strip():
            raise ValueError("question cannot be empty")

        if self.question.strip().casefold() != "what are the payment terms?":
            raise ValueError("Unsupported question")

        return self
