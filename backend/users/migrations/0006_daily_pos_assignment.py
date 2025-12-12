# Generated migration for DailyPOSAssignment model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0005_activate_pos_with_agents'),
    ]

    operations = [
        migrations.CreateModel(
            name='DailyPOSAssignment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('is_active', models.BooleanField(default=True)),
                ('agent', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='daily_pos_assignments', to=settings.AUTH_USER_MODEL)),
                ('assigned_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assigned_pos', to=settings.AUTH_USER_MODEL)),
                ('pos', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='daily_assignments', to='users.pointofsale')),
            ],
            options={
                'verbose_name': 'Daily POS Assignment',
                'verbose_name_plural': 'Daily POS Assignments',
                'ordering': ['-date', 'agent__username'],
                'unique_together': {('agent', 'date')},
            },
        ),
    ]

