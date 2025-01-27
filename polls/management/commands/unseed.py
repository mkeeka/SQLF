from django.core.management.base import BaseCommand 
from polls.models import User

class Command(BaseCommand):
    """Build automation command to unseed the database."""
    
    help = 'Unseeds the database of sample data'

    def handle(self, *args, **options):
        """Unseed the database."""

        User.objects.filter(is_staff=False).delete()
