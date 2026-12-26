import django.contrib.postgres.constraints
from django.contrib.postgres.operations import CreateExtension
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hotel', '0003_assign_legacy_booking_owner'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        CreateExtension('btree_gist'),
        migrations.AddConstraint(
            model_name='booking',
            constraint=django.contrib.postgres.constraints.ExclusionConstraint(expressions=[('room', '='), (models.Func(models.F('date_start'), models.F('date_end'), models.Value('[]'), function='daterange'), '&&')], name='exclude_overlapping_bookings'),
        ),
    ]
