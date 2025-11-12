# Generated manually to remove supervised_pos field

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_pointofsale_active'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='customuser',
            name='supervised_pos',
        ),
    ]
