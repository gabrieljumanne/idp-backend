import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import IdentityUserManager

class TrustLevel(models.IntegerChoices):
    UNVERIFIED      = 0, _('Unverified')
    CONTACT_VERIFIED = 1, _('Contact verified')
    DOCUMENT_UPLOADED = 2, _('Document uploaded')
    FULLY_VERIFIED  = 3, _('Fully verified')
    
class UserStatus(models.TextChoices):
    ACTIVE    = 'active',    _('Active')
    SUSPENDED = 'suspended', _('Suspended')
    BLOCKED   = 'blocked',   _('Blocked')
    PENDING   = 'pending',   _('Pending verification')
    
class IdentityUser(AbstractBaseUser, PermissionsMixin):
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    
    global_id = models.UUIDField(
        unique=True,
        default=uuid.uuid4,
        editable=False,
        db_index=True,
        help_text=_('Public identifier shared with integrated services. Never expose raw PII.'),
    )

    # --- Contact channels ---
    email = models.EmailField(
        _('email address'),
        unique=True,
        db_index=True,
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        unique=True,
        help_text=_('E.164 format: +255712345678'),
    )

    # --- Core identity (from ID document) ---
    full_name = models.CharField(max_length=255)
    date_of_birth = models.DateField(blank=True, null=True)
    nationality = models.CharField(
        max_length=2,
        blank=True,
        null=True,
        help_text=_('ISO 3166-1 alpha-2 country code'),
    )
    national_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text=_('National ID or passport number — stored encrypted in production'),
    )
    
    gender = models.CharField(max_length=20, blank=True, null=True)
    preferred_language = models.CharField(max_length=10, default='en')

    # --- Trust and status ---
    trust_level = models.IntegerField(
        choices=TrustLevel.choices,
        default=TrustLevel.UNVERIFIED,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=UserStatus.choices,
        default=UserStatus.PENDING,
        db_index=True,
    )
    
    # --- Verification flags ---
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    phone_verified_at = models.DateTimeField(blank=True, null=True)

    # --- Django required fields ---
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    # --- Timestamps ---
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_at = models.DateTimeField(blank=True, null=True)

    objects = IdentityUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']
    
    class Meta: 
        db_table = 'identity_user'
        verbose_name = _('identity user')
        verbose_name_plural = _('identity users')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'status']),
            models.Index(fields=['global_id', 'trust_level']),
        ]
    
    #Methods 
    
    def __str__(self):
        return f'{self.full_name} <{self.email}>'
    
    def get_full_name(self):
        return self.full_name
    
    def get_short_name(self):
        return self.full_name.split()[0] if self.full_name else self.email
    
    def mark_email_verified(self):
        self.email_verified = True
        self.email_verified_at = timezone.now()
        if self.status == UserStatus.PENDING:
            self.status = UserStatus.ACTIVE
        self._upgrade_trust_level()
        self.save(update_fields=[
            'email_verified', 'email_verified_at', 'status', 'trust_level', 'updated_at'
        ])
        
    def mark_phone_verified(self):
        self.phone_verified = True
        self.phone_verified_at = timezone.now()
        self._upgrade_trust_level()
        self.save(update_fields=[
            'phone_verified', 'phone_verified_at', 'trust_level', 'updated_at'
        ])
    
    def _upgrade_trust_level(self):
        """Automatically upgrade the trust level based on verified signals"""
        if self.email_verified and self.phone_verified:
            if self.trust_level < TrustLevel.CONTACT_VERIFIED:
                self.trust_level = TrustLevel.CONTACT_VERIFIED
                
    def is_locked(self):
        return self.status == UserStatus.BLOCKED
    
    def is_suspended(self):
        return self.status == UserStatus.SUSPENDED
    
    @property
    def identity_claims(self):
        """The minimal claim set we expose to integrated services via OIDC tokens."""
        return {
            'sub': str(self.global_id),
            'name': self.full_name,
            'email': self.email,
            'email_verified': self.email_verified,
            'phone_number': self.phone_number,
            'phone_number_verified': self.phone_verified,
            'trust_level': self.trust_level,
            'preferred_language': self.preferred_language,
        }
    
class AuditEventType(models.TextChoices):
    
    # --- Registration events ---
    REGISTRATION_STARTED       = 'registration.started',       _('Registration started')
    REGISTRATION_COMPLETED     = 'registration.completed',     _('Registration completed')
    
    # --- Email & phone verification ---
    EMAIL_VERIFICATION_SENT    = 'email.verification_sent',    _('Email verification sent')
    EMAIL_VERIFIED             = 'email.verified',             _('Email verified')
    PHONE_VERIFICATION_SENT    = 'phone.verification_sent',    _('Phone verification sent')
    PHONE_VERIFIED             = 'phone.verified',             _('Phone verified')

    # --- Login events ---
    LOGIN_SUCCESS              = 'login.success',              _('Login success')
    LOGIN_FAILED               = 'login.failed',               _('Login failed')
    LOGIN_BLOCKED              = 'login.blocked',              _('Login blocked — account locked')
    LOGOUT                     = 'logout',                     _('Logout')
    
    # --- Password events ---
    PASSWORD_CHANGED           = 'password.changed',           _('Password changed')
    PASSWORD_RESET_REQUESTED   = 'password.reset_requested',   _('Password reset requested')
    PASSWORD_RESET_COMPLETED   = 'password.reset_completed',   _('Password reset completed')

    # --- MFA events ---
    MFA_ENROLLED               = 'mfa.enrolled',               _('MFA enrolled')
    MFA_VERIFIED               = 'mfa.verified',               _('MFA code verified')
    MFA_FAILED                 = 'mfa.failed',                 _('MFA code failed')
    MFA_DISABLED               = 'mfa.disabled',               _('MFA disabled')
    BACKUP_CODE_USED           = 'mfa.backup_code_used',       _('Backup code used')

    # --- Verification / trust events ---
    DOCUMENT_SUBMITTED         = 'verification.document_submitted', _('ID document submitted')
    DOCUMENT_APPROVED          = 'verification.document_approved',  _('ID document approved')
    DOCUMENT_REJECTED          = 'verification.document_rejected',  _('ID document rejected')
    TRUST_LEVEL_UPGRADED       = 'trust.level_upgraded',            _('Trust level upgraded')

    # --- OAuth / token events ---
    TOKEN_ISSUED               = 'token.issued',               _('Token issued')
    TOKEN_REVOKED              = 'token.revoked',              _('Token revoked')
    TOKEN_INTROSPECTED         = 'token.introspected',         _('Token introspected')
    OAUTH_AUTH_CODE_ISSUED     = 'oauth.auth_code_issued',     _('OAuth authorization code issued')
    OAUTH_AUTH_CODE_EXCHANGED  = 'oauth.auth_code_exchanged',  _('OAuth authorization code exchanged')

    # --- Account management events ---
    ACCOUNT_SUSPENDED          = 'account.suspended',          _('Account suspended')
    ACCOUNT_BLOCKED            = 'account.blocked',            _('Account blocked')
    ACCOUNT_REACTIVATED        = 'account.reactivated',        _('Account reactivated')
    PROFILE_UPDATED            = 'profile.updated',            _('Profile updated')


class AuditEvent(models.Model):
    """Append-only event log. No update, no delete — ever."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    
    user = models.ForeignKey(
        'users.IdentityUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_events',
        db_index=True,
        help_text=_('Null for system-level events or pre-authentication failures.'),
    )
    
    event_type = models.CharField(
        max_length =60, 
        choices=AuditEventType.choices,
        db_index= True
    )

    # --- Request context ---
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text=_('Client IP at time of event'),
    )
    
    user_agent = models.TextField(
        blank=True,
        null=True,
        help_text=_('Browser / app user-agent string'),
    )
    
    # --- Service context (for OAuth events) ---
    service_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text=_('client_application.name — which service triggered this event'),
    )
    
    # --- Flexible payload ---
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text=_('Any extra structured data relevant to this event type'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )
    
    class Meta:
        db_table = 'audit_event'
        verbose_name = _('audit event')
        verbose_name_plural = _('audit events')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'event_type']),
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
        ]

    def __str__(self):
        user_ref = str(self.user.email) if self.user else 'anonymous'
        return f'[{self.event_type}] {user_ref} @ {self.created_at}'

    def save(self, *args, **kwargs):
        """prevents updates """
        """forcing immutable object no modify  it after creation """
        if self.pk and AuditEvent.objects.filter(pk=self.pk).exists():
            raise PermissionError(
                "Audit record are immutable", 
                'They can not be update after creation'
            )
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        raise PermissionError(
            'AuditEvent records cannot be deleted. '
            'They are a permanent security record.'
        )
        