from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from library.workflow import ROLE_GROUPS


class Command(BaseCommand):
    help = "Create or refresh the role groups (Reviewer, Proofreader, Course Manager). Safe to run again."

    def handle(self, *args, **options):
        for name, codenames in ROLE_GROUPS.items():
            group, _ = Group.objects.get_or_create(name=name)
            perms = Permission.objects.filter(codename__in=codenames)
            missing = set(codenames) - set(perms.values_list("codename", flat=True))
            if missing:
                self.stderr.write(f"{name}: missing permissions {sorted(missing)}. Run migrate first.")
            group.permissions.set(perms)
            self.stdout.write(f"{name}: {perms.count()} permissions")
