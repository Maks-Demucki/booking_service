import pytest
from rest_framework import status


@pytest.mark.django_db
def test_rooms_list_is_public_and_returns_json(client):
    response = client.get("/api/v1/rooms/")

    assert response.status_code == status.HTTP_200_OK
    assert response["Content-Type"] == "application/json"
    assert response.json() == []


@pytest.mark.django_db
def test_room_mutations_are_staff_only(user_client):
    response = user_client.post(
        "/api/v1/rooms/",
        {"title": "New room", "price": 100},
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_booking_creation_requires_authentication(client):
    response = client.post(
        "/api/v1/bookings/",
        {"room_id": 1, "date_start": "2031-02-01", "date_end": "2031-02-03"},
        format="json",
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
