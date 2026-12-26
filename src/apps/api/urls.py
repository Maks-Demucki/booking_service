from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.api.views import BookingViewSet, HotelRoomViewSet, RegisterViewSet

app_name = "api"

v1_router = DefaultRouter()

v1_router.register("rooms", HotelRoomViewSet, basename="rooms")
v1_router.register("bookings", BookingViewSet, basename="bookings")
v1_router.register("register", RegisterViewSet, basename="register")

urlpatterns = [
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api:schema"), name="swagger-ui"),
    path("v1/", include(v1_router.urls)),
]
