from datetime import timedelta

from django.utils import timezone
import pytest
from rest_framework import status

from apps.hotel.models import Booking, HotelRoom


@pytest.mark.django_db
def test_staff_can_create_room_and_receives_id(staff_client):
    response = staff_client.post(
        "/api/v1/rooms/",
        {"title": "Deluxe", "price": 250},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert set(response.json()) == {"id"}
    assert HotelRoom.objects.get(pk=response.json()["id"]).title == "Deluxe"


@pytest.mark.django_db
def test_room_list_can_be_ordered_by_price(client):
    HotelRoom.objects.create(title="Expensive", price=300)
    HotelRoom.objects.create(title="Cheap", price=80)

    response = client.get("/api/v1/rooms/?ordering=-price")

    assert response.status_code == status.HTTP_200_OK
    assert [item["price"] for item in response.json()] == [300, 80]


@pytest.mark.django_db
def test_room_list_can_be_ordered_by_creation_date(client):
    older_room = HotelRoom.objects.create(title="Older", price=100)
    HotelRoom.objects.create(title="Newer", price=100)
    older_time = timezone.now() - timedelta(days=1)
    HotelRoom.objects.filter(pk=older_room.pk).update(created_at=older_time)

    response = client.get("/api/v1/rooms/?ordering=created_at")

    assert response.status_code == status.HTTP_200_OK
    assert [item["title"] for item in response.json()] == ["Older", "Newer"]


@pytest.mark.django_db
def test_owner_can_create_and_filter_bookings(user, user_client, room):
    other_room = HotelRoom.objects.create(title="Other room", price=200)
    first = user_client.post(
        "/api/v1/bookings/",
        {
            "room_id": room.pk,
            "date_start": "2031-02-10",
            "date_end": "2031-02-12",
        },
        format="json",
    )
    second = user_client.post(
        "/api/v1/bookings/",
        {
            "room_id": room.pk,
            "date_start": "2031-02-01",
            "date_end": "2031-02-03",
        },
        format="json",
    )
    user_client.post(
        "/api/v1/bookings/",
        {
            "room_id": other_room.pk,
            "date_start": "2031-03-01",
            "date_end": "2031-03-03",
        },
        format="json",
    )

    response = user_client.get(f"/api/v1/bookings/?room_id={room.pk}")

    assert first.status_code == status.HTTP_201_CREATED
    assert second.status_code == status.HTTP_201_CREATED
    assert set(first.json()) == {"booking_id"}
    assert response.status_code == status.HTTP_200_OK
    assert [item["date_start"] for item in response.json()] == [
        "2031-02-01",
        "2031-02-10",
    ]
    assert all(set(item) == {"booking_id", "date_start", "date_end"} for item in response.json())
    assert Booking.objects.get(pk=first.json()["booking_id"]).owner == user


@pytest.mark.django_db
def test_users_only_see_and_delete_their_own_bookings(user, user_client, other_user_client, room):
    booking = Booking.objects.create(
        owner=user,
        room=room,
        date_start="2031-02-01",
        date_end="2031-02-03",
    )

    assert user_client.get("/api/v1/bookings/").json()[0]["booking_id"] == booking.pk
    assert other_user_client.get("/api/v1/bookings/").json() == []
    assert (
        other_user_client.get(f"/api/v1/bookings/{booking.pk}/").status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        other_user_client.delete(f"/api/v1/bookings/{booking.pk}/").status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        user_client.delete(f"/api/v1/bookings/{booking.pk}/").status_code
        == status.HTTP_204_NO_CONTENT
    )


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("date_start", "date_end"),
    (
        ("not-a-date", "2031-02-03"),
        ("2031-02-03", "2031-02-03"),
        ("2031-02-04", "2031-02-03"),
    ),
)
def test_booking_rejects_invalid_dates(user_client, room, date_start, date_end):
    response = user_client.post(
        "/api/v1/bookings/",
        {"room_id": room.pk, "date_start": date_start, "date_end": date_end},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert Booking.objects.count() == 0


@pytest.mark.django_db
def test_booking_rejects_overlapping_dates(user, user_client, room):
    Booking.objects.create(
        owner=user,
        room=room,
        date_start="2031-02-01",
        date_end="2031-02-04",
    )

    response = user_client.post(
        "/api/v1/bookings/",
        {
            "room_id": room.pk,
            "date_start": "2031-02-03",
            "date_end": "2031-02-05",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert Booking.objects.count() == 1


@pytest.mark.django_db
def test_booking_rejects_inclusive_shared_end_date(user, user_client, room):
    Booking.objects.create(
        owner=user,
        room=room,
        date_start="2031-02-01",
        date_end="2031-02-04",
    )

    response = user_client.post(
        "/api/v1/bookings/",
        {
            "room_id": room.pk,
            "date_start": "2031-02-04",
            "date_end": "2031-02-06",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert Booking.objects.count() == 1


@pytest.mark.django_db
def test_deleting_room_deletes_its_bookings(staff_client, user, room):
    booking = Booking.objects.create(
        owner=user,
        room=room,
        date_start="2031-02-01",
        date_end="2031-02-03",
    )

    response = staff_client.delete(f"/api/v1/rooms/{room.pk}/")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not HotelRoom.objects.filter(pk=room.pk).exists()
    assert not Booking.objects.filter(pk=booking.pk).exists()
