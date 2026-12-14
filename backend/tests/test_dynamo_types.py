from decimal import Decimal
from app.services.dynamo_types import to_dynamo, from_dynamo


def test_float_decimal_round_trip():
    source = {"lat": 28.6139, "nested": [1.25, {"x": 2.5}]}
    encoded = to_dynamo(source)
    assert isinstance(encoded["lat"], Decimal)
    assert from_dynamo(encoded) == source
