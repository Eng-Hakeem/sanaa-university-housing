"""
Accounts Views: Real DB Authentication, SAAR Student Registration, Profile, Password Security,
Staff RBAC Management, and Student Password Recovery Requests.
"""
import secrets
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import PasswordResetRequest, Role, User, UserRole
from apps.admissions.services import register_student_via_saar
from apps.core.models import AuditLog
from apps.core.services import log_audit, notify_student
from apps.governance.models import HousingBranch
from apps.housing.models import Building
from apps.operations.services import handle_student_portal_post
from apps.saar.client import list_saar_directory_samples
from apps.saar.models import Student


def _home_for_user(user: User) -> str:
    if user.must_change_password:
        return '/accounts/security/'
    if user.role == Role.Code.STUDENT and not user.is_superuser:
        return '/student/'
    from apps.core.models import SystemConfiguration
    if (user.is_superuser or user.role in {Role.Code.SYS_ADMIN, Role.Code.HOUSING_DIRECTOR}) and SystemConfiguration.get_solo().needs_initial_setup:
        return '/setup-wizard/'
    if user.role == Role.Code.HOSPITAL_STAFF:
        return '/integrations/hospital/'
    if user.role == Role.Code.SECURITY_STAFF:
        return '/integrations/security/'
    return '/'


def login_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'forgot_password':
            ident = (request.POST.get('identifier') or '').strip()
            phone = (request.POST.get('phone') or '').strip()
            authority = (request.POST.get('target_authority') or 'ALL').strip()
            note = (request.POST.get('note') or '').strip()
            target_u = User.objects.filter(username=ident).first()
            st = Student.objects.filter(university_id=ident).first()
            ref_code = f'SU-PWD-{secrets.token_hex(3).upper()}'
            PasswordResetRequest.objects.create(
                ref_code=ref_code,
                identifier=ident,
                phone=phone,
                target_authority=authority,
                note=note,
                target_user=target_u,
                student=st,
            )
            messages.success(request, f'تم إرسال طلب استعادة كلمة المرور بنجاح (المرجع: {ref_code}).')
            return redirect('login')

        if act == 'check_reset_status':
            ident = (request.POST.get('identifier') or '').strip()
            u = User.objects.filter(username=ident).first()
            if u and u.must_change_password:
                messages.success(request, 'تمت الموافقة وتعيين كلمة مرورك المؤقتة إلى (123456)؛ سجل دخولك بها الآن.')
            elif PasswordResetRequest.objects.filter(identifier=ident, resolved=False).exists():
                messages.info(request, 'طلب استعادة كلمة المرور الخاص بك قيد المراجعة حالياً.')
            else:
                messages.info(request, 'لا يوجد طلب استعادة معلق لهذا الرقم حالياً.')
            return redirect('login')

        uname = (request.POST.get('username') or '').strip()
        pw = request.POST.get('password') or ''
        user = authenticate(request, username=uname, password=pw)
        if user and user.is_active:
            login(request, user)
            log_audit(user, 'تسجيل دخول للنظام', f'دخول المستخدم {user.username}', 'User', user.id, request=request)
            return redirect(_home_for_user(user))
        messages.error(request, 'الرقم الجامعي / اسم المستخدم أو كلمة المرور غير صحيحة.')

    return render(request, 'accounts/login.html')


def register_student_saar_view(request):
    if request.method == 'POST':
        uid = (request.POST.get('university_id') or '').strip()
        pw = request.POST.get('password') or ''
        conf = request.POST.get('confirm_password') or ''
        if pw != conf:
            messages.error(request, 'كلمتا المرور غير متطابقتين.')
        else:
            ok, msg_or_app_no, new_user = register_student_via_saar(uid, pw, request.POST, request.FILES, request=request)
            if ok and new_user:
                login(request, new_user)
                messages.success(request, f'تم إنشاء حسابك ورفع طلب التسكين (#{msg_or_app_no}) في قاعدة البيانات بنجاح!')
                return redirect('student_portal_dashboard')
            messages.error(request, msg_or_app_no)

    reg_set = set(User.objects.values_list('username', flat=True))
    samples = list_saar_directory_samples(registered_usernames=reg_set)
    return render(request, 'accounts/register_saar.html', {
        'saar_directory': samples,
        'saar_cs_samples': samples['cs_batch'],
        'saar_other_samples': samples['other_colleges'],
        'saar_total_count': samples['total_count'],
    })


def logout_view(request):
    logout(request)
    return redirect('login')


def quick_switch_role_view(request):
    uname = (request.GET.get('u') or '').strip()
    next_url = (request.GET.get('next') or '').strip()
    target = User.objects.filter(username=uname, is_active=True).first()
    if target:
        login(request, target, backend='django.contrib.auth.backends.ModelBackend')
        messages.info(request, f'تم التبديل السريع إلى دور: {target.get_roles_display()} ({target.full_name})')
        return redirect(next_url or _home_for_user(target))
    return redirect('login')


@login_required
def profile_view(request):
    user: User = request.user
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'change_password':
            cur = request.POST.get('current_password') or ''
            new_pw = request.POST.get('new_password') or ''
            conf = request.POST.get('confirm_password') or ''
            if not user.check_password(cur):
                messages.error(request, 'كلمة المرور الحالية غير صحيحة.')
                return redirect('change_password')
            if len(new_pw) < 6 or new_pw != conf:
                messages.error(request, 'يرجى التأكد من تطابق كلمة المرور الجديدة وألا تقل عن 6 خانات.')
                return redirect('change_password')
            was_temp = user.must_change_password
            user.set_password(new_pw)
            user.must_change_password = False
            user.save(update_fields=['password', 'must_change_password'])
            update_session_auth_hash(request, user)
            log_audit(user, 'تغيير كلمة المرور', 'تحديث كلمة مرور الحساب', 'User', user.id, request=request)
            messages.success(request, 'تم تحديث كلمة المرور في قاعدة البيانات بنجاح ✓')
            if was_temp and user.role == Role.Code.STUDENT:
                return redirect('student_portal_dashboard')
            return redirect('change_password')

        if act in {'update_student_profile', 'update_student_guardian'}:
            ok, msg = handle_student_portal_post(user, act, request.POST, request.FILES, request=request)
            messages.success(request, msg) if ok else messages.warning(request, msg)
            return redirect('profile')

        user.first_name = (request.POST.get('first_name') or user.first_name).strip()
        user.last_name = (request.POST.get('last_name') or user.last_name).strip()
        user.job_title = (request.POST.get('job_title') or user.job_title).strip()
        user.phone_number = (request.POST.get('phone_number') or user.phone_number).strip()
        user.email = (request.POST.get('email') or user.email).strip()
        user.save()
        log_audit(user, 'تحديث الملف الشخصي', user.full_name, 'User', user.id, request=request)
        messages.success(request, 'تم حفظ بيانات الملف الشخصي في قاعدة البيانات ✓')
        return redirect('profile')

    ctx = {
        'role_assignments': user.role_assignments.filter(is_active=True).select_related('role', 'branch', 'building'),
        'recent_my_logs': AuditLog.objects.filter(user=user)[:8],
    }
    return render(request, 'accounts/profile.html', ctx)


@login_required
def change_password_view(request):
    return render(request, 'accounts/change_password.html')


def _reset_account_password_to_default(identifier: str, actor: User):
    u = User.objects.filter(username=identifier).first()
    st = Student.objects.filter(university_id=identifier).select_related('user').first()
    if not u and st and st.user:
        u = st.user
    if u:
        u.set_password('123456')
        u.must_change_password = True
        u.save(update_fields=['password', 'must_change_password'])
    PasswordResetRequest.objects.filter(identifier=identifier, resolved=False).update(
        resolved=True,
        resolved_by=actor,
        resolved_at=timezone.now(),
    )
    if st:
        notify_student(st, 'تمت إعادة تعيين كلمة المرور إلى (123456)', 'يمكنك الآن تسجيل الدخول بالكلمة المؤقتة (123456) وتعيين كلمة مرور جديدة.')
    log_audit(actor, 'إعادة تعيين كلمة مرور إلى 123456', f'الحساب: {identifier}', 'User', u.id if u else identifier)
    return u


@login_required
def users_list_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_user':
            uname = (request.POST.get('username') or '').strip()
            pw = request.POST.get('password') or 'Staff#2026'
            role_code = request.POST.get('role') or Role.Code.REGISTRATION_STAFF
            if uname and not User.objects.filter(username=uname).exists():
                nu = User.objects.create_user(
                    username=uname,
                    password=pw,
                    first_name=(request.POST.get('first_name') or uname).strip(),
                    last_name=(request.POST.get('last_name') or '').strip(),
                    email=(request.POST.get('email') or '').strip(),
                    phone_number=(request.POST.get('phone_number') or '').strip(),
                    role=role_code,
                    is_staff=True,
                )
                role_obj = Role.objects.filter(code=role_code).first()
                scope_raw = request.POST.get('scope_type') or 'GLOBAL'
                branch = HousingBranch.objects.filter(id=request.POST.get('branch_id') or 0).first() if scope_raw in {'BRANCH', 'BUILDING'} or request.POST.get('branch_id') else None
                bldg = Building.objects.filter(id=request.POST.get('building_id') or 0).first() if scope_raw == 'BUILDING' or request.POST.get('building_id') else None
                if bldg and not branch:
                    branch = bldg.branch
                scope = UserRole.ScopeType.BUILDING if bldg else (UserRole.ScopeType.BRANCH if branch else UserRole.ScopeType.UNIVERSITY)
                if role_obj:
                    UserRole.objects.create(user=nu, role=role_obj, scope_type=scope, branch=branch, building=bldg, is_primary=True, assigned_by=request.user)
                for extra_code in request.POST.getlist('additional_roles'):
                    if extra_code and extra_code != role_code:
                        er = Role.objects.filter(code=extra_code).first()
                        if er:
                            UserRole.objects.get_or_create(user=nu, role=er, defaults={'scope_type': scope, 'branch': branch, 'building': bldg, 'is_primary': False, 'assigned_by': request.user})
                log_audit(request.user, 'إنشاء حساب موظف جديد', f'{nu.username} ({nu.get_role_display()})', 'User', nu.id, request=request)
                messages.success(request, f'تم إنشاء حساب الموظف ({nu.username}) في قاعدة البيانات ✓')
            else:
                messages.error(request, 'اسم المستخدم موجود مسبقاً أو غير صالح.')
        elif act == 'edit_user':
            u = get_object_or_404(User, id=request.POST.get('user_id') or 0)
            u.first_name = (request.POST.get('first_name') or u.first_name).strip()
            u.last_name = (request.POST.get('last_name') or u.last_name).strip()
            u.phone_number = (request.POST.get('phone_number') or u.phone_number).strip()
            if request.POST.get('role'):
                u.role = request.POST['role']
            new_pw = (request.POST.get('password') or '').strip()
            if len(new_pw) >= 6:
                u.set_password(new_pw)
                u.must_change_password = False
            u.save()

            scope_raw = request.POST.get('scope_type') or 'GLOBAL'
            branch = None if scope_raw == 'GLOBAL' else HousingBranch.objects.filter(id=request.POST.get('branch_id') or 0).first()
            bldg = Building.objects.filter(id=request.POST.get('building_id') or 0).first() if scope_raw == 'BUILDING' else None
            if bldg and not branch:
                branch = bldg.branch
            scope = UserRole.ScopeType.BUILDING if bldg else (UserRole.ScopeType.BRANCH if branch else UserRole.ScopeType.UNIVERSITY)

            UserRole.objects.filter(user=u).delete()
            main_role = Role.objects.filter(code=u.role).first()
            if main_role:
                UserRole.objects.create(user=u, role=main_role, scope_type=scope, branch=branch, building=bldg, is_primary=True, assigned_by=request.user)
            for extra_code in request.POST.getlist('additional_roles'):
                if extra_code and extra_code != u.role:
                    er = Role.objects.filter(code=extra_code).first()
                    if er:
                        UserRole.objects.get_or_create(user=u, role=er, defaults={'scope_type': scope, 'branch': branch, 'building': bldg, 'is_primary': False, 'assigned_by': request.user})
            log_audit(request.user, 'تحديث صلاحيات ونطاق موظف', f'{u.username} ({u.get_role_display()})', 'User', u.id, request=request)
            messages.success(request, f'تم تحديث بيانات وصلاحيات الموظف ({u.full_name}) بنجاح ✓')
        elif act == 'toggle_active':
            u = get_object_or_404(User, id=request.POST.get('user_id') or 0)
            if u != request.user:
                u.is_active = not u.is_active
                u.save(update_fields=['is_active'])
                messages.info(request, f'تم تحديث حالة تفعيل الحساب ({u.username}).')
        elif act in {'reset_password', 'reset_student_password'}:
            ident = (request.POST.get('identifier') or '').strip()
            if not ident and request.POST.get('user_id'):
                tu = User.objects.filter(id=request.POST.get('user_id')).first()
                ident = tu.username if tu else ''
            if not ident and request.POST.get('student_id'):
                ts = Student.objects.filter(id=request.POST.get('student_id')).first()
                ident = ts.university_id if ts else ''
            if ident:
                _reset_account_password_to_default(ident, request.user)
                messages.success(request, f'تمت إعادة تعيين كلمة المرور للحساب ({ident}) إلى (123456) ✓')
        elif act == 'dismiss_reset_request':
            PasswordResetRequest.objects.filter(resolved=False).update(resolved=True, resolved_by=request.user, resolved_at=timezone.now())
            messages.info(request, 'تم إغلاق طلب الاستعادة.')
        return redirect('users_list')

    sq = (request.GET.get('student_q') or '').strip()
    staff_qs = User.objects.exclude(role=Role.Code.STUDENT).prefetch_related('role_assignments__role', 'role_assignments__branch', 'role_assignments__building').order_by('id')
    students_qs = Student.objects.select_related('user', 'eligible_branch').order_by('-id')
    if sq:
        students_qs = students_qs.filter(Q(university_id__icontains=sq) | Q(full_name__icontains=sq) | Q(phone__icontains=sq))
    open_reqs = PasswordResetRequest.objects.filter(resolved=False).select_related('student', 'target_user')

    staff_role_choices = [c for c in Role.Code.choices if c[0] != Role.Code.STUDENT]
    return render(request, 'accounts/users_list.html', {
        'users': staff_qs,
        'users_list': staff_qs,
        'total_users_count': staff_qs.count(),
        'active_users_count': staff_qs.filter(is_active=True).count(),
        'total_students_count': Student.objects.count(),
        'total_roles_count': len(staff_role_choices),
        'students_list': students_qs[:150],
        'student_query': sq,
        'pending_reset_requests': open_reqs,
        'pending_reset_count': open_reqs.count(),
        'default_reset_password': '123456',
        'role_choices': staff_role_choices,
        'roles': Role.objects.exclude(code=Role.Code.STUDENT),
        'branches': HousingBranch.objects.all(),
        'buildings': Building.objects.select_related('branch').all(),
    })


@login_required
def student_password_requests_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        ident = (request.POST.get('identifier') or '').strip()
        if act == 'reset_student_password' and ident:
            _reset_account_password_to_default(ident, request.user)
            messages.success(request, f'تمت إعادة تعيين كلمة مرور الطالب ({ident}) إلى (123456) ✓')
        elif act == 'dismiss_request':
            ref = (request.POST.get('ref_code') or '').strip()
            if ref:
                PasswordResetRequest.objects.filter(ref_code=ref).update(resolved=True)
            else:
                PasswordResetRequest.objects.filter(resolved=False).update(resolved=True)
            messages.info(request, 'تمت أرشفة الطلب.')
        return redirect('student_password_requests')

    q = (request.GET.get('q') or '').strip()
    st_qs = Student.objects.select_related('user', 'eligible_branch').order_by('university_id')
    if q:
        st_qs = st_qs.filter(Q(university_id__icontains=q) | Q(full_name__icontains=q) | Q(phone__icontains=q))
    rows = [
        {
            'student': s,
            'user': s.user,
            'branch_name': s.eligible_branch.name if s.eligible_branch else 'فرع الطلاب',
            'must_change_password': s.user.must_change_password if s.user else False,
        }
        for s in st_qs[:50]
    ]
    open_reqs = PasswordResetRequest.objects.filter(resolved=False).select_related('student', 'target_user')
    return render(request, 'accounts/student_password_requests.html', {
        'pending_requests': open_reqs,
        'pending_count': open_reqs.count(),
        'student_rows': rows,
        'total_scoped_students': Student.objects.count(),
        'search_query': q,
        'default_reset_password': '123456',
        'actor_role_display': request.user.get_roles_display(),
    })
