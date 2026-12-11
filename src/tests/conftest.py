import pytest
from rest_framework.test import APIClient

from apps.hotel.models import HotelRoom


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(
        username="booking-user",
        email="booking-user@example.com",
        password="Strong-test-password-123",
    )


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user(
        username="other-user",
        email="other-user@example.com",
        password="Strong-test-password-123",
    )


@pytest.fixture
def staff_user(django_user_model):
    return django_user_model.objects.create_user(
        username="staff-user",
        email="staff-user@example.com",
        password="Strong-test-password-123",
        is_staff=True,
    )


@pytest.fixture
def user_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def other_user_client(other_user):
    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


@pytest.fixture
def staff_client(staff_user):
    client = APIClient()
    client.force_authenticate(user=staff_user)
    return client


@pytest.fixture
def room(db):
    return HotelRoom.objects.create(title="Standard room", price=100)
