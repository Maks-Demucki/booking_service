from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework import serializers

from apps.hotel.models import Booking, HotelRoom

User = get_user_model()


class HotelRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotelRoom
        fields = ("id", "title", "price")


class HotelRoomCreateResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotelRoom
        fields = ("id",)


class BookingSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(source="id", read_only=True)

    class Meta:
        model = Booking
        fields = ("booking_id", "room_id", "date_start", "date_end")


class BookingWriteSerializer(serializers.ModelSerializer):
    room_id = serializers.PrimaryKeyRelatedField(
        source="room",
        queryset=HotelRoom.objects.all(),
    )

    class Meta:
        model = Booking
        fields = ("room_id", "date_start", "date_end")

    def validate(self, attrs):
        instance = self.instance
        room = attrs.get("room") or (instance.room if instance else None)
        start = attrs.get("date_start") or (instance.date_start if instance else None)
        end = attrs.get("date_end") or (instance.date_end if instance else None)

        if start and end and start >= end:
            raise serializers.ValidationError(
                {"date_end": "Дата окончания должна быть позже даты начала."}
            )

        if room and start and end:
            overlaps = Booking.objects.filter(
                room=room,
                date_start__lte=end,
                date_end__gte=start,
            )
            if instance:
                overlaps = overlaps.exclude(pk=instance.pk)
            if overlaps.exists():
                raise serializers.ValidationError("Номер уже забронирован на эти даты.")
        return attrs


class BookingCreateResponseSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(source="id", read_only=True)

    class Meta:
        model = Booking
        fields = ("booking_id",)


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password", "password_confirm")

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password": "Пароли не совпадают."})

        try:
            validate_password(attrs["password"])
        except ValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)}) from e

        if User.objects.filter(email=attrs["email"]).exists():
            raise serializers.ValidationError(
                {"email": "Пользователь с таким email уже существует."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        try:
            return User.objects.create_user(
                username=validated_data["username"],
                email=validated_data["email"],
                password=validated_data["password"],
            )
        except IntegrityError as e:
            if "unique_email" in str(e):
                raise serializers.ValidationError(
                    {"email": "Пользователь с таким email уже существует."}
                ) from e
            raise
