from django_filters import FilterSet, NumberFilter

from apps.hotel.models import Booking


class BookingFilter(FilterSet):
    room_id = NumberFilter(field_name="room")

    class Meta:
        model = Booking
        fields = ("room",)
