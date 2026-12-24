from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.core.validators import MinValueValidator
from django.db import models


class HotelRoom(models.Model):
    """Модель номера отеля."""

    title = models.CharField(max_length=128)
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Определяет поведение и свойства модели HotelRoom."""

        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gt=0),
                name="hotelroom_price_gt_zero",
            ),
        ]

    def __str__(self):
        return self.title


class Booking(models.Model):
    """Модель бронирования."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    room = models.ForeignKey(HotelRoom, on_delete=models.CASCADE)
    date_start = models.DateField()
    date_end = models.DateField()

    class Meta:
        constraints = [
            ExclusionConstraint(
                name="exclude_overlapping_bookings",
                expressions=[
                    ("room", "="),
                    (
                        models.Func(
                            models.F("date_start"),
                            models.F("date_end"),
                            models.Value("[]"),
                            function="daterange",
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
            )
        ]

    def __str__(self):
        return f"{self.room} ({self.date_start} — {self.date_end})"
