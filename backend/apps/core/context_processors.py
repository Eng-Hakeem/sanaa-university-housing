"""
Global Template Context Processor — queries live SQLite DB for header badges,
current academic year, RBAC permissions, and student state-driven `p` dictionary.
"""
from apps.accounts.models import PasswordResetRequest, Role
from apps.core.models import Notification, SystemConfiguration
from apps.core.permissions import QUICK_SWITCH_ROLES, get_perms_for_user
from apps.governance.models import HousingYear


def housing_portal_context(request):
    user = getattr(request, 'user', None)
    perms = get_perms_for_user(user)
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()

    unread_count = 0
    recent_notifs = []
    pending_pwd_count = 0
    student_p = None

    if user and user.is_authenticated:
        if user.role == Role.Code.STUDENT and not user.is_superuser:
            qs = Notification.objects.filter(recipient_user=user)
            if hasattr(user, 'student_profile') and user.student_profile:
                qs = Notification.objects.filter(student=user.student_profile) | qs
                qs = qs.distinct().order_by('-created_at')
            unread_count = qs.filter(is_read=False).count()
            recent_notifs = list(qs[:5])
            from apps.admissions.selectors import build_student_portal_payload
            student_p = build_student_portal_payload(user)
        else:
            qs = Notification.objects.filter(recipient_user=user).order_by('-created_at')
            if not qs.exists():
                qs = Notification.objects.filter(recipient_user__isnull=True, student__isnull=True).order_by('-created_at')
            unread_count = qs.filter(is_read=False).count()
            recent_notifs = list(qs[:5])
            pending_pwd_count = PasswordResetRequest.objects.filter(resolved=False).count()

    sys_config = SystemConfiguration.get_solo()
    ctx = {
        'sys_config': sys_config,
        'perms': perms,
        'current_academic_year': current_year,
        'quick_switch_roles': QUICK_SWITCH_ROLES,
        'unread_notifications_count': unread_count,
        'recent_navbar_notifications': recent_notifs,
        'pending_student_pwd_requests_count': pending_pwd_count,
    }
    if student_p is not None:
        ctx['p'] = student_p
    return ctx
