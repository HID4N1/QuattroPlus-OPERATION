from django_cron import CronJobBase, Schedule
from django.core.management import call_command

class UpdateQuotasCronJob(CronJobBase):
    RUN_AT_TIMES = ['00:01']  # Run daily at 12:01 AM (after day ends)

    schedule = Schedule(run_at_times=RUN_AT_TIMES)
    code = 'quotas.update_quotas' 

    def do(self):
        call_command('update_quotas')
