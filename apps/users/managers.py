from django.contrib.auth.models import BaseUserManager
from django.utils.translation import gettext_lazy as _

#user management class 

class IdentityUserManager(BaseUserManager):
    def create_user(self, email, full_name, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email address is required'))
        if not full_name:
            raise ValueError(_('Full name is required'))

        email = self.normalize_email(email)
        user = self.model(email=email, full_name=full_name, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, full_name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)

        if not extra_fields.get('is_staff'):
            raise ValueError(_('Superuser must have is_staff=True'))
        if not extra_fields.get('is_superuser'):
            raise ValueError(_('Superuser must have is_superuser=True'))

        from .models import UserStatus, TrustLevel
        extra_fields.setdefault('status', UserStatus.ACTIVE)
        extra_fields.setdefault('trust_level', TrustLevel.FULLY_VERIFIED)

        return self.create_user(email, full_name, password, **extra_fields)
    
    def active(self):
        from .models import UserStatus
        return self.get_queryset().filter(status=UserStatus.ACTIVE)
    
    def verified(self):
        from .models import TrustLevel
        return self.active().filter(trust_level__gte=TrustLevel.CONTACT_VERIFIED)
