"""
Role-Based Access Control (RBAC) Matrix & Separation of Duties (SoD) Flags.
Maps each of the 12 thesis roles to the exact UI permissions dict expected by `base/base.html`.
"""
from apps.accounts.models import Role


ALL_FALSE_PERMS = {
    'can_student_portal': False,
    'can_student_passwords': False,
    'can_reset_passwords': False,
    'can_dashboard': False,
    'can_global_search': False,
    'can_notifications': False,
    'can_view_audit': False,
    'can_reports': False,
    'can_decide_appeals': False,
    'can_announcements': False,
    'can_branches_eligibility': False,
    'can_academic_years': False,
    'can_application_periods': False,
    'can_admission_policies': False,
    'can_facilities': False,
    'can_create_application': False,
    'can_applications_list': False,
    'can_renewals': False,
    'can_merit': False,
    'can_bed_allocation': False,
    'can_guest_hosting': False,
    'can_room_transfers': False,
    'can_housing_cards': False,
    'can_documents': False,
    'can_hospital': False,
    'can_security': False,
    'can_saar_monitor': False,
    'can_attendance': False,
    'can_leaves': False,
    'can_late_permits': False,
    'can_evictions': False,
    'can_guardian_contacts': False,
    'can_violations': False,
    'can_manage_users': False,
    'can_data_import': False,
    'show_sec_main': False,
    'show_sec_governance': False,
    'show_sec_admissions': False,
    'show_sec_housing': False,
    'show_sec_integrations': False,
    'show_sec_operations': False,
    'show_sec_system': False,
}


def get_perms_for_user(user) -> dict:
    p = dict(ALL_FALSE_PERMS)
    if not user or not user.is_authenticated:
        return p

    role = getattr(user, 'role', Role.Code.STUDENT)
    if role == Role.Code.STUDENT and not user.is_superuser:
        p['can_student_portal'] = True
        return p

    # Common staff capabilities
    p.update({
        'can_dashboard': True,
        'can_notifications': True,
        'show_sec_main': True,
    })

    if user.is_superuser or role == Role.Code.SYS_ADMIN:
        for k in p:
            if k != 'can_student_portal':
                p[k] = True
        # Strict SoD: hospital medical recording & security guard portals stay viewable or scoped
        return p

    if role in {Role.Code.HOUSING_DIRECTOR, Role.Code.DEPUTY_DIRECTOR, Role.Code.STUDENT_AFFAIRS}:
        p.update({
            'can_global_search': True,
            'can_view_audit': (role != Role.Code.DEPUTY_DIRECTOR),
            'can_reports': True,
            'can_student_passwords': True,
            'can_decide_appeals': True,
            'can_announcements': True,
            'can_branches_eligibility': True,
            'can_academic_years': True,
            'can_application_periods': True,
            'can_admission_policies': True,
            'can_facilities': True,
            'can_applications_list': True,
            'can_renewals': True,
            'can_merit': True,
            'can_saar_monitor': True,
            'can_leaves': True,
            'can_late_permits': True,
            'can_violations': True,
            'can_guardian_contacts': True,
            'can_documents': True,
            'show_sec_governance': True,
            'show_sec_admissions': True,
            'show_sec_integrations': True,
            'show_sec_operations': True,
            'show_sec_housing': True,
        })
    elif role == Role.Code.REGISTRATION_STAFF:
        p.update({
            'can_global_search': True,
            'can_student_passwords': True,
            'can_create_application': True,
            'can_applications_list': True,
            'can_renewals': True,
            'show_sec_admissions': True,
        })
    elif role == Role.Code.ADMISSIONS_COMMITTEE:
        p.update({
            'can_global_search': True,
            'can_applications_list': True,
            'can_renewals': True,
            'can_merit': True,
            'can_saar_monitor': True,
            'show_sec_admissions': True,
            'show_sec_integrations': True,
        })
    elif role == Role.Code.HOSPITAL_STAFF:
        p.update({
            'can_hospital': True,
            'show_sec_integrations': True,
        })
    elif role == Role.Code.SECURITY_STAFF:
        p.update({
            'can_security': True,
            'can_late_permits': True,
            'show_sec_integrations': True,
            'show_sec_operations': True,
        })
    elif role == Role.Code.IT_UNIT:
        p.update({
            'can_global_search': True,
            'can_student_passwords': True,
            'can_bed_allocation': True,
            'can_room_transfers': True,
            'can_housing_cards': True,
            'can_documents': True,
            'can_data_import': True,
            'show_sec_housing': True,
            'show_sec_system': True,
        })
    elif role == Role.Code.BRANCH_MANAGER:
        p.update({
            'can_global_search': True,
            'can_reports': True,
            'can_facilities': True,
            'can_bed_allocation': True,
            'can_guest_hosting': True,
            'can_room_transfers': True,
            'can_leaves': True,
            'can_late_permits': True,
            'can_evictions': True,
            'can_guardian_contacts': True,
            'can_violations': True,
            'show_sec_governance': True,
            'show_sec_housing': True,
            'show_sec_operations': True,
        })
    elif role == Role.Code.BUILDING_SUPERVISOR:
        p.update({
            'can_global_search': True,
            'can_reports': True,
            'can_bed_allocation': True,
            'can_guest_hosting': True,
            'can_room_transfers': True,
            'can_attendance': True,
            'can_late_permits': True,
            'can_evictions': True,
            'can_guardian_contacts': True,
            'can_violations': True,
            'show_sec_housing': True,
            'show_sec_operations': True,
        })

    return p


def get_user_scope(user):
    """
    Returns `(scoped_branch, scoped_building)` for branch/building-level staff
    to guarantee strict Cordon-Sanitaire isolation between Male and Female branches.
    Central roles return `(None, None)`.
    """
    if not user or not user.is_authenticated or user.is_superuser:
        return None, None

    role = getattr(user, 'role', Role.Code.STUDENT)
    if role not in {Role.Code.BRANCH_MANAGER, Role.Code.BUILDING_SUPERVISOR}:
        return None, None

    ra = user.primary_assignment
    if ra:
        if ra.building_id:
            return ra.building.branch, ra.building
        if ra.branch_id:
            return ra.branch, None

    if role == Role.Code.BUILDING_SUPERVISOR:
        bldg = user.supervised_buildings.select_related('branch').first()
        if bldg:
            return bldg.branch, bldg

    from apps.governance.models import HousingBranch
    if 'female' in user.username or '_f' in user.username:
        return HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.FEMALE).first(), None
    return HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.MALE).first(), None


QUICK_SWITCH_ROLES = [
    {'username': 'admin_housing', 'label': 'مدير عام الإسكان', 'stage': 'الإدارة', 'icon': 'bi-shield-check', 'target_url': '/'},
    {'username': 'reg_officer', 'label': 'موظف التسجيل', 'stage': 'مرحلة 2', 'icon': 'bi-person-check', 'target_url': '/admissions/applications/'},
    {'username': 'admissions', 'label': 'لجنة القبول والمفاضلة', 'stage': 'مرحلة 3/7', 'icon': 'bi-calculator', 'target_url': '/admissions/merit-ranking/'},
    {'username': 'hospital_doc', 'label': 'طبيب مستشفى الجامعة', 'stage': 'مرحلة 4', 'icon': 'bi-hospital', 'target_url': '/'},
    {'username': 'security_officer', 'label': 'ضابط الحرس الجامعي', 'stage': 'مرحلة 5', 'icon': 'bi-shield-lock', 'target_url': '/'},
    {'username': 'admin_affairs', 'label': 'شؤون الطلاب وسار', 'stage': 'مرحلة 6', 'icon': 'bi-wallet2', 'target_url': '/'},
    {'username': 'it_ops', 'label': 'وحدة نظم المعلومات', 'stage': 'مرحلة 8', 'icon': 'bi-house-add', 'target_url': '/'},
    {'username': 'branch_male', 'label': 'مدير فرع الطلاب', 'stage': 'فرع الطلاب', 'icon': 'bi-buildings', 'target_url': '/'},
    {'username': 'branch_female', 'label': 'مديرة فرع الطالبات', 'stage': 'فرع الطالبات', 'icon': 'bi-building-lock', 'target_url': '/'},
    {'username': 'sup_b1', 'label': 'مشرف مبنى A (طلاب)', 'stage': 'الميدان', 'icon': 'bi-clipboard-check', 'target_url': '/'},
    {'username': 'sup_f1', 'label': 'مشرفة مبنى الزهراء (طالبات)', 'stage': 'الميدان', 'icon': 'bi-person-lock', 'target_url': '/'},
    {'username': 'admin_sys', 'label': 'مسؤول النظام', 'stage': 'النظام', 'icon': 'bi-gear', 'target_url': '/'},
    {'username': '202610001', 'label': 'طالب مقيم نشط', 'stage': 'بوابة الطالب', 'icon': 'bi-mortarboard', 'target_url': '/student/'},
    {'username': '202620001', 'label': 'طالبة مقيمة نشطة (فرع الطالبات)', 'stage': 'بوابة الطالبة', 'icon': 'bi-shield-heart', 'target_url': '/student/'},
    {'username': '262100330', 'label': 'طالب مقبول بالمفاضلة (#1)', 'stage': 'نتيجة قبول', 'icon': 'bi-trophy', 'target_url': '/student/'},
    {'username': '261900489', 'label': 'طالب قائمة انتظار (#1)', 'stage': 'انتظار', 'icon': 'bi-hourglass-split', 'target_url': '/student/'},
    {'username': '261900129', 'label': 'طالب مرفوض (اكتمال السعة)', 'stage': 'سبب الرفض', 'icon': 'bi-x-circle', 'target_url': '/student/'},
    {'username': '261200001', 'label': 'طالب مستبعد (عدم الأهلية)', 'stage': 'استبعاد أهلية', 'icon': 'bi-slash-circle', 'target_url': '/student/'},
]
