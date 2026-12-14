from app.domain.geo import haversine_km, travel_minutes


def test_haversine_and_travel():
    assert haversine_km(28.6139, 77.2090, 28.6139, 77.2090) == 0.0
    distance = haversine_km(28.6139, 77.2090, 28.7041, 77.1025)
    assert 10 < distance < 15
    assert travel_minutes(28.6139, 77.2090, 28.7041, 77.1025) > 0
