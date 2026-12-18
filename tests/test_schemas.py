import pytest
from pydantic import ValidationError
from app.schemas import Event

BASE = {"event_id":"e1", "document_id":"d1", "revision":1, "operation":"upsert", "supplier":"Acme", "visibility":"finance", "excerpt":"Net 30"}

def test_valid_upsert():
    assert Event.model_validate(BASE).operation == "upsert"

def test_withdraw_omits_upsert_fields():
    event = Event.model_validate({"event_id":"e2", "document_id":"d1", "revision":2, "operation":"withdraw"})
    assert event.operation == "withdraw"

@pytest.mark.parametrize("field", ["supplier", "visibility", "excerpt"])
def test_withdraw_rejects_even_explicit_null(field):
    payload = {"event_id":"e2", "document_id":"d1", "revision":2, "operation":"withdraw", field:None}
    with pytest.raises(ValidationError):
        Event.model_validate(payload)

def test_unknown_fields_rejected():
    with pytest.raises(ValidationError):
        Event.model_validate({**BASE, "company":"wrong-tenant"})

def test_revision_must_be_positive_integer():
    with pytest.raises(ValidationError):
        Event.model_validate({**BASE, "revision":0})
