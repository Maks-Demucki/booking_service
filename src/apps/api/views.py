from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.filters import OrderingFilter
from rest_framework.mixins import CreateModelMixin
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from apps.api.filters import BookingFilter
from apps.api.permissions import IsAdminOrReadOnly, IsOwnerOrReadOnly
from apps.api.serializers import (
    BookingCreateResponseSerializer,
    BookingSerializer,
    BookingWriteSerializer,
    HotelRoomCreateResponseSerializer,
    HotelRoomSerializer,
    RegisterSerializer,
)
from apps.hotel.models import Booking, HotelRoom

User = get_user_model()


class HotelRoomViewSet(ModelViewSet):
    queryset = HotelRoom.objects.all()
    serializer_class = HotelRoomSerializer
    permission_classes = (IsAdminOrReadOnly,)
    filter_backends = (OrderingFilter,)
    ordering_fields = ("price", "created_at")

    @extend_schema(request=HotelRoomSerializer, responses={201: HotelRoomCreateResponseSerializer})
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        response_serializer = HotelRoomCreateResponseSerializer(serializer.instance)
        headers = self.get_success_headers(response_serializer.data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class BookingViewSet(ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = (IsOwnerOrReadOnly,)
    filter_backends = (DjangoFilterBackend, OrderingFilter)
    filterset_class = BookingFilter
    ordering = ("date_start",)

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return Booking.objects.none()
        queryset = Booking.objects.select_related("room", "owner")
        return queryset.filter(owner=self.request.user)

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return BookingWriteSerializer
        return BookingSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @extend_schema(request=BookingSerializer, responses={201: BookingCreateResponseSerializer})
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            self.perform_create(serializer)
        except IntegrityError as e:
            if "exclude_overlapping_bookings" in str(e):
                return Response(
                    {"detail": "Номер уже забронирован на эти даты."},
                    status=status.HTTP_409_CONFLICT,
                )
            raise

        response_serializer = BookingCreateResponseSerializer(serializer.instance)
        headers = self.get_success_headers(response_serializer.data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        try:
            self.perform_update(serializer)
        except IntegrityError as e:
            if "exclude_overlapping_bookings" in str(e):
                return Response(
                    {"detail": "Номер уже забронирован на эти даты."},
                    status=status.HTTP_409_CONFLICT,
                )
            raise
        return Response(serializer.data)


class RegisterViewSet(CreateModelMixin, GenericViewSet):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = (AllowAny,)
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        request=RegisterSerializer,
        responses={
            201: {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "example": "Пользователь успешно зарегистрирован.",
                    }
                },
            }
        },
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"message": "Пользователь успешно зарегистрирован."}, status=status.HTTP_201_CREATED
        )
