"""
Core Audit, Sensitive Access, and Notification Services.
"""
from apps.core.models import AuditLog, Notification, SensitiveAccessLog
from apps.governance.models import HousingYear


def _client_ip(request) -> str | None:
    if not request:
        return None
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_audit(
    user,
    action: str,
    details: str,
    model_name: str = '',
    object_id: str | int = '',
    reason: str = '',
    branch=None,
    academic_year=None,
    request=None,
) -> AuditLog:
    actor = user if (user and getattr(user, 'is_authenticated', False)) else None
    role_label = actor.get_roles_display() if actor else 'النظام'
    if academic_year is None:
        academic_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first()
    return AuditLog.objects.create(
        user=actor,
        user_role=role_label,
        action=action,
        model_name=model_name,
        object_id=str(object_id or ''),
        details=details,
        reason=reason,
        ip_address=_client_ip(request),
        branch=branch,
        academic_year=academic_year,
    )


def log_sensitive_access(
    user,
    student,
    access_purpose: str,
    target_model: str = 'HousingApplication',
    target_object_id: str | int = '',
    category: str = 'FEMALE_STUDENT_FILE',
    request=None,
) -> SensitiveAccessLog:
    actor = user if (user and getattr(user, 'is_authenticated', False)) else None
    role_label = actor.get_roles_display() if actor else 'النظام'
    return SensitiveAccessLog.objects.create(
        user=actor,
        user_role=role_label,
        category=category,
        student=student,
        target_model=target_model,
        target_object_id=str(target_object_id or ''),
        access_purpose=access_purpose,
        branch=student.eligible_branch if student else None,
        ip_address=_client_ip(request),
    )


def notify_student(student, title: str, message: str, notif_type: str = 'WORKFLOW_UPDATE', related_model: str = '', related_id: str | int = '') -> Notification:
    return Notification.objects.create(
        recipient_user=student.user if student else None,
        student=student,
        notification_type=notif_type,
        title=title,
        message=message,
        related_model=related_model,
        related_object_id=str(related_id or ''),
    )


def notify_staff(title: str, message: str, recipient=None, notif_type: str = 'STAFF_ALERT') -> Notification:
    return Notification.objects.create(
        recipient_user=recipient,
        notification_type=notif_type,
        title=title,
        message=message,
    )
