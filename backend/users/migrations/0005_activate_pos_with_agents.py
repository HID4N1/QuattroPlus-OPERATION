# Generated manually to activate POS with assigned agents

from django.db import migrations


def activate_pos_with_agents(apps, schema_editor):
    """
    Set active=True for POS that have at least one agent assigned.
    """
    PointOfSale = apps.get_model('users', 'PointOfSale')
    PointOfSale.objects.filter(agents__isnull=False).distinct().update(active=True)


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0004_remove_customuser_supervised_pos'),
    ]

    operations = [
        migrations.RunPython(activate_pos_with_agents),
    ]
