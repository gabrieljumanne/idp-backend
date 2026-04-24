import logging 
from typing import Optional

logger = logging.getLogger(__name__)

def log_event(
    event_type: str,
    user=None, 
    request=None,
    service_name:Optional[str] =None,
    meta_data: Optional[dict]=None    
    )->None:
    """
    central fuction of the auditing powered by logging 
    
    Usage:
    from apps.users.audit import log_event
    from apps.users.models import AuditEventType

    log_event(
        event_type=AuditEventType.LOGIN_SUCCESS,
        user=user,
        request=request,
        metadata={'method': 'email_password'},
    )
    
    """
    from .models import AuditEvent
    
    ip_address = None 
    user_agent = None 
    
    if request is not None: 
        ip_address = _extract_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
        
    try:
        AuditEvent.objects.create(
            user=user,
            event_type=event_type,
            ip_address=ip_address,
            user_agent=user_agent,
            service_name=service_name,
            metadata=meta_data or {},
        )
    except Exception as exc:
        """logger the error that will be risen , main request should not stop"""
        logger.error(
            'Failed to write audit event [%s] for user [%s]: %s',
            event_type,
            getattr(user, 'email', 'unknown'),
            str(exc),
        )
        




def _extract_ip(request)->Optional[str]:
    """
    Extract real client IP, accounting for reverse proxies and load balancers.
    X-Forwarded-For can be spoofed — in production, trust only the first IP
    and configure your proxy to strip/overwrite this header.
    
    """
    
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        #take the first ip-address in the chain 
        return x_forwarded_for.split(',')[0].strip()
    
    return request.META.get('REMOTE_ADDR')
        
    