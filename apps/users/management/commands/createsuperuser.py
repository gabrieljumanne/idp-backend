from django.contrib.auth.management.commands.createsuperuser import Command as BaseCommand


class Command(BaseCommand):
    """Custom createsuperuser command for IdentityUser model."""
    
    def handle(self, *args, **options):
        # Ensure we're prompting interactively to capture all required fields
        options['interactive'] = True
        
        # Call the parent command handler
        super().handle(*args, **options)