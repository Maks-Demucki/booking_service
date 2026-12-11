from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_legacy_booking_owner(apps, schema_editor):
    database = schema_editor.connection.alias
    Booking = apps.get_model('hotel', 'Booking')
    bookings_without_owner = Booking.objects.using(database).filter(owner__isnull=True)

    if not bookings_without_owner.exists():
        return

    user_app, user_model = settings.AUTH_USER_MODEL.split('.')
    User = apps.get_model(user_app, user_model)
    manager = User._default_manager.db_manager(database)

    username = 'legacy-bookings'
    suffix = 1
    while manager.filter(username=username).exists():
        username = f'legacy-bookings-{suffix}'
        suffix += 1

    legacy_owner = manager.create(
        username=username,
        password='!',
        is_active=False,
    )
    bookings_without_owner.update(owner_id=legacy_owner.pk)


class Migration(migrations.Migration):

    dependencies = [
        ('hotel', '0002_booking_owner'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(
            assign_legacy_booking_owner,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name='booking',
            name='owner',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
