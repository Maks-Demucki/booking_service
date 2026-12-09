from django.contrib.auth import get_user_model
import pytest
from rest_framework import status


@pytest.mark.django_db
def test_user_can_register_and_obtain_jwt(client):
    payload = {
        "username": "new-user",
        "email": "new-user@example.com",
        "password": "Strong-test-password-123",
        "password_confirm": "Strong-test-password-123",
    }

    response = client.post("/api/v1/register/", payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    assert "password" not in response.json()
    user = get_user_model().objects.get(username=payload["username"])
    assert user.check_password(payload["password"])

    token_response = client.post(
        "/api/token/",
        {"username": payload["username"], "password": payload["password"]},
        format="json",
    )

    assert token_response.status_code == status.HTTP_200_OK
    assert {"access", "refresh"} <= token_response.json().keys()


@pytest.mark.django_db
def test_registration_rejects_mismatched_passwords(client):
    response = client.post(
        "/api/v1/register/",
        {
            "username": "mismatch-user",
            "email": "mismatch@example.com",
            "password": "Strong-test-password-123",
            "password_confirm": "Different-password-123",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert not get_user_model().objects.filter(username="mismatch-user").exists()


@pytest.mark.django_db
def test_registration_rejects_duplicate_email(client):
    get_user_model().objects.create_user(
        username="existing-user",
        email="duplicate@example.com",
        password="Strong-test-password-123",
    )

    response = client.post(
        "/api/v1/register/",
        {
            "username": "new-user",
            "email": "duplicate@example.com",
            "password": "Another-strong-password-123",
            "password_confirm": "Another-strong-password-123",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert get_user_model().objects.count() == 1


@pytest.mark.django_db
def test_refresh_endpoint_rotates_jwt(client, user):
    token_response = client.post(
        "/api/token/",
        {"username": user.username, "password": "Strong-test-password-123"},
        format="json",
    )

    response = client.post(
        "/api/token/refresh/",
        {"refresh": token_response.json()["refresh"]},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.json()
