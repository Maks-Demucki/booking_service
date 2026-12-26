from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connections
import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.api.serializers import RegisterSerializer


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
def test_registration_rejects_email_with_different_domain_case(client):
    get_user_model().objects.create_user(
        username="existing-domain-case",
        email="user@Example.COM",
        password="Strong-test-password-123",
    )

    response = client.post(
        "/api/v1/register/",
        {
            "username": "new-domain-case",
            "email": "user@example.com",
            "password": "Another-strong-password-123",
            "password_confirm": "Another-strong-password-123",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert get_user_model().objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_registration_with_different_domain_case_is_blocked(monkeypatch):
    first_payload = {
        "username": "first-case-user",
        "email": "CaseUser@EXAMPLE.COM",
        "password": "Strong-test-password-123",
        "password_confirm": "Strong-test-password-123",
    }
    second_payload = {
        "username": "second-case-user",
        "email": "caseuser@example.com",
        "password": "Another-strong-password-123",
        "password_confirm": "Another-strong-password-123",
    }

    validate_barrier = Barrier(2)
    original_validate = RegisterSerializer.validate

    def synchronized_validate(serializer, attrs):
        result = original_validate(serializer, attrs)
        validate_barrier.wait(timeout=5)
        return result

    monkeypatch.setattr(RegisterSerializer, "validate", synchronized_validate)

    def register(payload):
        connections.close_all()
        try:
            return APIClient().post("/api/v1/register/", payload, format="json")
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(register, (first_payload, second_payload)))

    assert sorted(response.status_code for response in responses) == [
        status.HTTP_201_CREATED,
        status.HTTP_400_BAD_REQUEST,
    ]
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
