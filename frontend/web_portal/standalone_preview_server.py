"""
Sana'a University Student Housing — 100% Standalone Frontend & Interactive Sequential Workflow Server.
Connects our Housing Portal to `saar_mock/saar_students_db.json` (simulated SAAR JSON database)
and runs the full sequential 8-stage housing workflow via `housing_workflow.py` with ZERO dependency
on `backend/` or external database engines.
"""

import copy
import datetime
import json
import mimetypes
import os
import pathlib
import secrets
import sys
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server


class ThreadedWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

TEMPLATES_DIR = HERE / 'templates'
STATIC_DIR = HERE / 'static'
BUNDLE_PATH = HERE / 'standalone_data' / 'mock_bundle.json'

import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='frontend-standalone-preview-key',
        ALLOWED_HOSTS=['*'],
        ROOT_URLCONF=__name__,
        INSTALLED_APPS=[],
        DATABASES={},
        LANGUAGE_CODE='ar',
        TIME_ZONE='Asia/Aden',
        USE_I18N=True,
        USE_TZ=True,
        STATIC_URL='/static/',
        FILE_UPLOAD_MAX_MEMORY_SIZE=15 * 1024 * 1024,
        DATA_UPLOAD_MAX_MEMORY_SIZE=20 * 1024 * 1024,
        MIDDLEWARE=[
            'django.middleware.common.CommonMiddleware',
        ],
        TEMPLATES=[
            {
                'BACKEND': 'django.template.backends.django.DjangoTemplates',
                'DIRS': [str(TEMPLATES_DIR)],
                'APP_DIRS': False,
                'OPTIONS': {
                    'context_processors': [
                        'django.template.context_processors.request',
                    ],
                },
            }
        ],
    )
    django.setup()

from django.core.handlers.wsgi import WSGIHandler
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string
from django.urls import path, re_path

import housing_workflow as hw


# ---------------------------------------------------------------------------
# Recursive Object Wrapper so Django Templates access dicts, lists.count, dates, Pages & Managers seamlessly
# ---------------------------------------------------------------------------
class AttrList(list):
    def count(self, *args):
        if not args:
            return len(self)
        return super().count(*args)


class AttrManager:
    def __init__(self, items):
        self._items = AttrList(wrap_ctx(x) for x in items)

    def all(self):
        return self._items

    def count(self):
        return len(self._items)

    def exists(self):
        return bool(self._items)

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)


class AttrPage:
    def __init__(self, data: dict):
        self.object_list = AttrList(wrap_ctx(x) for x in data.get('items', []))
        self.number = data.get('number', 1)
        self.has_previous = data.get('has_previous', False)
        self.has_next = data.get('has_next', False)
        self.previous_page_number = data.get('previous_page_number', 1)
        self.next_page_number = data.get('next_page_number', 1)
        self.paginator = wrap_ctx(data.get('paginator', {'num_pages': 1, 'count': len(self.object_list)}))

    def __iter__(self):
        return iter(self.object_list)

    def __len__(self):
        return len(self.object_list)


class AttrDict(dict):
    def __getattr__(self, name):
        if name in self:
            return self[name]
        if name == 'is_authenticated':
            return bool(self.get('username'))
        raise AttributeError(name)

    def __str__(self):
        if '__str__' in self:
            return str(self['__str__'])
        return super().__str__()


def wrap_ctx(val):
    if isinstance(val, dict):
        if '__dt__' in val:
            try:
                return datetime.datetime.fromisoformat(val['__dt__'])
            except Exception:
                return datetime.datetime.now(datetime.timezone.utc)
        if '__date__' in val:
            try:
                return datetime.date.fromisoformat(val['__date__'])
            except Exception:
                return datetime.date.today()
        if val.get('__page__'):
            return AttrPage(val)
        if val.get('__manager__'):
            return AttrManager(val.get('items', []))
        return AttrDict({k: wrap_ctx(v) for k, v in val.items()})
    if isinstance(val, list):
        return AttrList(wrap_ctx(x) for x in val)
    return val


# ---------------------------------------------------------------------------
# In-Memory + Persistent Runtime State
# ---------------------------------------------------------------------------
RAW_BUNDLE = json.loads(BUNDLE_PATH.read_text(encoding='utf-8'))
BASE_ACCOUNTS = {a['username']: copy.deepcopy(a) for a in RAW_BUNDLE.get('accounts', [])}
ACCOUNTS_BY_USER = copy.deepcopy(BASE_ACCOUNTS)
ACCOUNTS_BY_USER.update(copy.deepcopy(hw.STATE.get('registered_accounts', {})))

SESSIONS: dict[str, str] = {}
FLASH_MESSAGES: dict[str, list[dict]] = {}
PASSWORD_REQUESTS: list[dict] = []
STUDENT_NOTIFICATIONS: list[dict] = []

AUTHORITY_LABELS = {
    'ALL': 'شؤون الطلاب ومدير الإسكان ومدير الفرع',
    'STUDENT_AFFAIRS': 'نيابة شؤون الطلاب',
    'HOUSING_DIRECTOR': 'مدير عام الإسكان',
    'BRANCH_DIRECTOR': 'مدير فرع السكن',
}


def sync_accounts_from_workflow():
    for uname, uacc in hw.STATE.get('registered_accounts', {}).items():
        ACCOUNTS_BY_USER[uname] = uacc


class FlashMsg:
    def __init__(self, text: str, tags: str = 'success'):
        self.message = text
        self.tags = tags

    def __str__(self):
        return self.message


def _get_sid(request) -> str:
    return request.COOKIES.get('su_fe_sid') or 'default'


def add_flash(request, text: str, tags: str = 'success', sid: str | None = None):
    key = sid or _get_sid(request)
    FLASH_MESSAGES.setdefault(key, []).append({'text': text, 'tags': tags})


def pop_flashes(request) -> list[FlashMsg]:
    items = FLASH_MESSAGES.pop(_get_sid(request), [])
    return [FlashMsg(i['text'], i['tags']) for i in items]


def current_account(request) -> dict | None:
    sync_accounts_from_workflow()
    sid = request.COOKIES.get('su_fe_sid', '')
    uname = SESSIONS.get(sid)
    if uname and uname in ACCOUNTS_BY_USER:
        return ACCOUNTS_BY_USER[uname]
    return None


def build_quick_switch_roles() -> list[dict]:
    latest_app = None
    if hw.STATE['applications']:
        latest_app = sorted(hw.STATE['applications'].values(), key=lambda x: int(x['id']), reverse=True)[0]

    latest_app_url = f"/admissions/applications/{latest_app['id']}/" if latest_app else '/admissions/applications/'
    roles = []
    if latest_app:
        roles.append({
            'username': latest_app['student_university_id'],
            'label': f"الطالب: {latest_app['student_name'][:20]}",
            'stage': f"المرحلة {latest_app['current_step']}/8",
            'target_url': '/student/',
            'icon': 'bi-mortarboard-fill',
        })
    else:
        roles.append({
            'username': '202610001',
            'label': 'طالب مقيم تجريبي (عبدالله الشامي)',
            'stage': 'بوابة الطالب',
            'target_url': '/student/',
            'icon': 'bi-mortarboard-fill',
        })

    roles.extend([
        {
            'username': 'admissions',
            'label': 'لجنة القبول والتدقيق (د. سحر)',
            'stage': 'مراحل 2، 3، 7',
            'target_url': latest_app_url,
            'icon': 'bi-file-earmark-check-fill',
        },
        {
            'username': 'hospital_doc',
            'label': 'طبيب مستشفى الجامعة (د. عصام)',
            'stage': 'المرحلة 4',
            'target_url': '/integrations/hospital/',
            'icon': 'bi-hospital-fill',
        },
        {
            'username': 'security_officer',
            'label': 'ضابط الحرس الجامعي (م. ناصر)',
            'stage': 'المرحلة 5',
            'target_url': '/integrations/security/',
            'icon': 'bi-shield-lock-fill',
        },
        {
            'username': 'admin_affairs',
            'label': 'شؤون الطلاب / مزامنة حوافظ سار',
            'stage': 'المرحلة 6 + شامل',
            'target_url': '/integrations/saar-monitor/',
            'icon': 'bi-wallet2',
        },
        {
            'username': 'it_ops',
            'label': 'مسؤول التسكين والأسرة (م. ياسر)',
            'stage': 'المرحلة 8أ',
            'target_url': '/operations/bed-allocation/',
            'icon': 'bi-house-add-fill',
        },
        {
            'username': 'supervisor_m1',
            'label': 'مشرف المبنى / محضر الاستلام',
            'stage': 'المرحلة 8ب',
            'target_url': '/operations/bed-allocation/',
            'icon': 'bi-key-fill',
        },
    ])
    return roles


def _student_record_list() -> list[dict]:
    base_rows = copy.deepcopy(
        RAW_BUNDLE['routes'].get('student_password_requests', {}).get('context', {}).get('student_rows', [])
    )
    existing_uids = {r.get('student', {}).get('university_id') for r in base_rows}
    for uid, r_acc in hw.STATE.get('registered_accounts', {}).items():
        if uid not in existing_uids:
            base_rows.insert(0, {
                'student': {
                    'id': r_acc['id'],
                    'full_name': r_acc['full_name'],
                    'university_id': uid,
                    'phone': r_acc.get('phone_number', ''),
                    'branch_name': r_acc.get('branch_scope_display', 'فرع سكن الطلاب الجامعي'),
                    'user': {'username': uid, 'must_change_password': r_acc.get('must_change_password', False)},
                },
                'has_pending_request': False,
            })

    pending_uids = {r['identifier'] for r in PASSWORD_REQUESTS if not r.get('resolved')}
    for row in base_rows:
        st = row.get('student', {})
        uid = st.get('university_id')
        acc = ACCOUNTS_BY_USER.get(uid)
        if acc and st.get('user'):
            st['user']['must_change_password'] = acc.get('must_change_password', False)
        row['has_pending_request'] = uid in pending_uids
    return base_rows


# ---------------------------------------------------------------------------
# Central Page Renderer with Live Workflow State Injection
# ---------------------------------------------------------------------------
def render_page(request, route_key: str, extra_ctx: dict | None = None, override_template: str | None = None):
    acc = current_account(request)
    if route_key != 'login' and acc is None:
        default_u = RAW_BUNDLE['routes'].get(route_key, {}).get('default_role_user') or 'admin_affairs'
        if default_u.startswith('ROLE:'):
            rc = default_u.split(':', 1)[1]
            acc = next((a for a in ACCOUNTS_BY_USER.values() if rc in a.get('roles', [])), None)
        else:
            acc = ACCOUNTS_BY_USER.get(default_u) or next(iter(ACCOUNTS_BY_USER.values()), None)

    if acc and acc.get('must_change_password') and route_key not in {'login', 'profile'}:
        add_flash(request, 'يرجى تغيير كلمة المرور الافتراضية المؤقتة (123456) أولاً لتأمين حسابك.', 'warning')
        return redirect('profile')

    route_info = RAW_BUNDLE['routes'][route_key]
    template_name = override_template or route_info['template_name']
    ctx = copy.deepcopy(route_info['context'])
    ctx['quick_switch_roles'] = build_quick_switch_roles()

    open_pwd_reqs = [r for r in PASSWORD_REQUESTS if not r.get('resolved')]
    runtime_apps_sorted = [
        hw.build_application_template_obj(a)
        for a in sorted(hw.STATE['applications'].values(), key=lambda x: int(x['id']), reverse=True)
    ]

    if acc:
        ctx['user'] = copy.deepcopy(acc)
        ctx['user'].setdefault('get_full_name', acc.get('full_name', acc.get('username', '')))
        ctx['perms'] = copy.deepcopy(acc.get('perms', ctx.get('perms', {})))
        ctx['pending_student_pwd_requests_count'] = len(open_pwd_reqs)
        if acc.get('role') == 'STUDENT':
            st_notifs = hw.STATE['student_notifications'].get(acc['username'], [])
            ctx['unread_notifications_count'] = sum(1 for n in st_notifs if not n.get('is_read'))
            ctx['recent_navbar_notifications'] = copy.deepcopy(st_notifs[:5])
        else:
            stf_notifs = hw.STATE.get('staff_notifications', [])
            ctx['unread_notifications_count'] = sum(1 for n in stf_notifs if not n.get('is_read')) + ctx.get('unread_notifications_count', 0)
            if stf_notifs:
                ctx['recent_navbar_notifications'] = copy.deepcopy(stf_notifs[:5]) + ctx.get('recent_navbar_notifications', [])[:3]

    # --- Inject Dynamic Sequential State into Every Relevant Portal Screen ---
    if acc and acc.get('role') == 'STUDENT':
        base_student_p = ctx.get('p') or copy.deepcopy(RAW_BUNDLE['routes'].get('student_portal_dashboard', {}).get('context', {}).get('p', {}))
        ctx['p'] = hw.build_student_portal_p(acc['username'], base_student_p, acc)

    if route_key in {'student_portal_dashboard', 'student_portal_apply', 'student_portal_clearance', 'student_portal_operations'}:
        if acc and 'p' not in ctx:
            ctx['p'] = hw.build_student_portal_p(acc['username'], ctx.get('p', {}), acc)

    elif route_key == 'dashboard':
        ctx['total_apps'] = int(ctx.get('total_apps', 0)) + len(runtime_apps_sorted)
        ctx['merit_apps'] = int(ctx.get('merit_apps', 0)) + sum(1 for a in runtime_apps_sorted if a['merit_approved'])
        ctx['final_apps'] = int(ctx.get('final_apps', 0)) + sum(1 for a in runtime_apps_sorted if a['status'] in {'FINAL_APPROVED', 'BED_ALLOCATED'})
        ctx['active_residencies'] = int(ctx.get('active_residencies', 0)) + sum(1 for r in hw.STATE['residencies'] if r['status'] == 'ACTIVE')
        if runtime_apps_sorted and isinstance(ctx.get('recent_apps'), list):
            ctx['recent_apps'] = runtime_apps_sorted[:5] + ctx['recent_apps']

    elif route_key == 'applications_list':
        q = (request.GET.get('q') or '').strip()
        sel_branch = (request.GET.get('branch') or '').strip()
        sel_type = (request.GET.get('type') or '').strip()
        sel_status = (request.GET.get('status') or '').strip()

        base_items = ctx['applications']['items'] if isinstance(ctx.get('applications'), dict) else list(ctx.get('applications', []))
        combined = runtime_apps_sorted + base_items
        if q:
            combined = [
                a for a in combined
                if q in str(a.get('student_name', ''))
                or q in str(a.get('student_university_id', ''))
                or q in str(a.get('application_number', ''))
            ]
        if sel_branch:
            combined = [a for a in combined if str(a.get('branch_id', '')) == sel_branch]
        if sel_type:
            combined = [a for a in combined if str(a.get('application_type', '')) == sel_type]
        if sel_status:
            combined = [a for a in combined if str(a.get('status', '')) == sel_status]

        ctx['search_q'] = q
        ctx['selected_branch'] = sel_branch
        ctx['selected_type'] = sel_type
        ctx['selected_status'] = sel_status
        ctx['total_filtered_count'] = len(combined)
        ctx['applications'] = {
            '__page__': True,
            'items': combined,
            'number': 1,
            'has_previous': False,
            'has_next': False,
            'paginator': {'num_pages': 1, 'count': len(combined)},
        }

    elif route_key == 'run_merit_ranking':
        sel_bid = int(request.GET.get('branch_id') or 1)
        for item in ctx.get('branches_stats', []):
            bid = int(item['branch']['id'])
            extra_pending = sum(1 for a in runtime_apps_sorted if int(a['branch_id']) == bid and a['gate_status']['docs_ok'])
            item['pending_count'] = int(item.get('pending_count', 0)) + extra_pending
            if bid == sel_bid:
                ctx['selected_branch'] = item['branch']
                ctx['selected_policy'] = item.get('policy')
                ctx['selected_vacant_beds'] = item.get('vacant_beds', 50)

        branch_ranked = [
            a for a in runtime_apps_sorted
            if int(a['branch_id']) == sel_bid and (a['merit_approved'] or a['gate_status']['docs_ok'])
        ]
        for a in branch_ranked:
            if a['merit_score'] <= 0:
                hw.compute_merit_for_app(a)
        combined_ranked = sorted(
            branch_ranked + list(ctx.get('ranked_results', [])),
            key=lambda x: float(x.get('merit_score') or 0),
            reverse=True,
        )
        ctx['ranked_results'] = combined_ranked
        ctx['show_results'] = True

    elif route_key == 'hospital_portal':
        med_pending = [
            a for a in runtime_apps_sorted
            if a['status'] in {'MERIT_APPROVED', 'MEDICAL_REVIEW_REQUIRED'}
        ]
        med_records = [
            a['medical_record'] for a in runtime_apps_sorted
            if a.get('medical_record')
        ]
        ctx['pending_apps'] = med_pending + list(ctx.get('pending_apps', []))
        ctx['records'] = med_records + list(ctx.get('records', []))

    elif route_key == 'security_portal':
        sec_pending = [
            a for a in runtime_apps_sorted
            if a['status'] == 'SECURITY_PENDING'
        ]
        sec_records = [
            a['security_record'] for a in runtime_apps_sorted
            if a.get('security_record')
        ]
        ctx['pending_apps'] = sec_pending + list(ctx.get('pending_apps', []))
        ctx['records'] = sec_records + list(ctx.get('records', []))

    elif route_key == 'saar_monitor':
        runtime_hafs = []
        for a in runtime_apps_sorted:
            if a.get('hafitha_record'):
                h_copy = copy.deepcopy(a['hafitha_record'])
                h_copy['application'] = {
                    'id': a['id'],
                    'student_name': a['student_name'],
                    'student_university_id': a['student_university_id'],
                    'application_number': a['application_number'],
                }
                runtime_hafs.append(h_copy)
        all_hafs = runtime_hafs + list(ctx.get('hafithas', []))
        ctx['hafithas'] = all_hafs
        ctx['paid_count'] = sum(1 for h in all_hafs if h.get('status') == 'PAID')
        ctx['unpaid_count'] = sum(1 for h in all_hafs if h.get('status') != 'PAID')
        ctx['receipts_count'] = sum(1 for h in all_hafs if h.get('exception_receipt_path'))

    elif route_key == 'bed_allocation':
        avail_beds = hw.get_enriched_available_beds(ctx.get('available_beds', []))
        final_apps = [a for a in runtime_apps_sorted if a['status'] == 'FINAL_APPROVED']
        all_approved = final_apps + list(ctx.get('approved_apps', []))
        proposals_rows = []
        for fa in final_apps:
            proposals_rows.append({
                'app': fa,
                'proposal': hw.STATE['proposals'].get(str(fa['id'])),
            })
        proposals_rows.extend(list(ctx.get('apps_with_proposals', [])))
        ctx['available_beds'] = avail_beds
        ctx['approved_apps'] = all_approved
        ctx['apps_with_proposals'] = proposals_rows
        ctx['residencies'] = copy.deepcopy(hw.STATE['residencies']) + list(ctx.get('residencies', []))
        ctx['can_allocate'] = True

    elif route_key == 'housing_cards':
        runtime_cards = []
        for r in hw.STATE['residencies']:
            if r.get('card_record'):
                c = copy.deepcopy(r['card_record'])
                c['residency'] = r
                runtime_cards.append(c)
        if isinstance(ctx.get('cards'), list):
            ctx['cards'] = runtime_cards + ctx['cards']

    elif route_key == 'student_password_requests':
        q = (request.GET.get('q') or '').strip()
        rows = _student_record_list()
        if q:
            rows = [
                r for r in rows
                if q in str(r.get('student', {}).get('university_id', ''))
                or q in str(r.get('student', {}).get('full_name', ''))
                or q in str(r.get('student', {}).get('phone', ''))
            ]
        ctx['pending_requests'] = open_pwd_reqs
        ctx['pending_count'] = len(open_pwd_reqs)
        ctx['student_rows'] = rows
        ctx['search_query'] = q
        ctx['default_reset_password'] = '123456'
        if acc:
            ctx['actor_role_display'] = acc.get('get_roles_display', '')

    elif route_key == 'users_list':
        sq = (request.GET.get('student_q') or '').strip()
        ctx['pending_reset_requests'] = open_pwd_reqs
        ctx['pending_reset_count'] = len(open_pwd_reqs)
        ctx['default_reset_password'] = '123456'
        ctx['student_query'] = sq
        for uid, r_acc in hw.STATE.get('registered_accounts', {}).items():
            ctx.setdefault('students_list', []).insert(0, {
                'id': r_acc['id'],
                'university_id': uid,
                'full_name': r_acc['full_name'],
                'phone': r_acc.get('phone_number', ''),
                'branch_name': r_acc.get('branch_scope_display', ''),
                'user': {'username': uid, 'must_change_password': r_acc.get('must_change_password', False)},
            })
        if sq:
            ctx['students_list'] = [
                s for s in ctx.get('students_list', [])
                if sq in str(s.get('university_id', '')) or sq in str(s.get('full_name', '')) or sq in str(s.get('phone', ''))
            ]

    if extra_ctx:
        ctx.update(extra_ctx)

    wrapped = wrap_ctx(ctx)
    wrapped['messages'] = pop_flashes(request)
    wrapped['csrf_token'] = 'standalone-frontend-csrf-token'
    from django.template import engines
    for loader in engines['django'].engine.template_loaders:
        if hasattr(loader, 'reset'):
            loader.reset()
    html = render_to_string(template_name, wrapped, request=request)
    resp = HttpResponse(html)
    resp['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return resp


# ---------------------------------------------------------------------------
# Password Reset Helpers
# ---------------------------------------------------------------------------
def _record_forgot_request(identifier: str, phone: str, authority: str = 'ALL', note: str = '') -> dict:
    sync_accounts_from_workflow()
    acc = ACCOUNTS_BY_USER.get(identifier)
    st_name = acc['full_name'] if acc else f'الطالب ({identifier})'
    auth_key = authority if authority in AUTHORITY_LABELS else 'ALL'
    auth_label = AUTHORITY_LABELS[auth_key]
    ref_code = f"SU-PWD-{secrets.token_hex(3).upper()}"
    title = f"طلب تغيير كلمة المرور من الطالب: {st_name} ({identifier}) [{ref_code}]"
    note_part = f" — ملاحظة: ({note})" if note else ""
    msg = (
        f"وردت رسالة طلب تغيير كلمة المرور من الطالب ({st_name}) — الرقم الجامعي: ({identifier}) — "
        f"هاتف التواصل: {phone} — موجّه إلى: ({auth_label}){note_part}. "
        f"يمكنك البحث عن الطالب والضغط على «تغيير كلمة المرور» لإعادتها افتراضياً إلى (123456) وإشعار الطالب."
    )
    req_obj = {
        'notification_id': len(PASSWORD_REQUESTS) + 100,
        'ref_code': ref_code,
        'title': title,
        'message': msg,
        'created_at': {'__dt__': datetime.datetime.now(datetime.timezone.utc).isoformat()},
        'student': {'id': 1, 'full_name': st_name, 'university_id': identifier, 'phone': phone},
        'student_name': st_name,
        'branch_name': 'فرع سكن الطلاب الجامعي',
        'identifier': identifier,
        'phone': phone,
        'target_authority': auth_key,
        'target_authority_label': auth_label,
        'can_reset': True,
        'resolved': False,
    }
    PASSWORD_REQUESTS.insert(0, req_obj)
    return req_obj


def _reset_password_to_123456(identifier: str, actor_acc: dict | None):
    sync_accounts_from_workflow()
    target = ACCOUNTS_BY_USER.get(identifier) or ACCOUNTS_BY_USER.get('202610001')
    if target:
        target['password'] = '123456'
        target['must_change_password'] = True
        if identifier in hw.STATE['registered_accounts']:
            hw.STATE['registered_accounts'][identifier]['password'] = '123456'
            hw.STATE['registered_accounts'][identifier]['must_change_password'] = True
            hw.save_runtime_state()
    for r in PASSWORD_REQUESTS:
        if r['identifier'] == identifier or not identifier:
            r['resolved'] = True
    actor_title = (
        f"{actor_acc.get('get_role_display', 'الإدارة')} ({actor_acc.get('full_name', '')})"
        if actor_acc else 'إدارة السكن وشؤون الطلاب'
    )
    notif_msg = f'تمت الاستجابة لطلبك من قِبل {actor_title} وتغيير كلمة مرور حسابك افتراضياً إلى (123456). يمكنك الآن تسجيل الدخول بها وتعيين كلمة مرور شخصية جديدة.'
    STUDENT_NOTIFICATIONS.insert(0, {
        'id': len(STUDENT_NOTIFICATIONS) + 500,
        'type': 'APPLICATION_STATUS',
        'type_display': 'تحديث حالة الحساب',
        'title': 'تم تغيير كلمة المرور الخاصة بك إلى (123456)',
        'message': notif_msg,
        'is_read': False,
        'created_at': hw.now_iso(),
    })
    if identifier:
        hw.add_student_notif(identifier, 'تم تغيير كلمة المرور الخاصة بك إلى (123456)', notif_msg)
        hw.save_runtime_state()
    return target


# ---------------------------------------------------------------------------
# Auth & SAAR Registration Views
# ---------------------------------------------------------------------------
def register_student_saar_view(request):
    if request.method == 'POST':
        uid = (request.POST.get('university_id') or '').strip()
        pw = request.POST.get('password') or ''
        conf = request.POST.get('confirm_password') or ''
        if pw != conf:
            add_flash(request, 'كلمتا المرور غير متطابقتين؛ يرجى المحاولة مرة أخرى.', 'danger')
        else:
            ok, msg_or_app_no, new_acc = hw.register_student_and_create_application(
                uid=uid,
                password=pw,
                form_data=request.POST,
                files_dict=request.FILES,
                base_accounts=BASE_ACCOUNTS,
            )
            if ok and new_acc:
                sync_accounts_from_workflow()
                sid = secrets.token_hex(12)
                SESSIONS[sid] = new_acc['username']
                resp = redirect('student_portal_dashboard')
                resp.set_cookie('su_fe_sid', sid, httponly=True, samesite='Lax')
                add_flash(
                    request,
                    f'تم إنشاء حسابك وربطه بسجلك في نظام سار ورفع طلب التسكين (#{msg_or_app_no}) مع وثائق إثبات الهوية بنجاح! طلبك الآن في المرحلة (2 من 8): تدقيق الوثائق.',
                    'success',
                    sid=sid,
                )
                return resp
            add_flash(request, msg_or_app_no, 'danger')

    ctx = {
        'saar_directory': hw.list_saar_directory_samples(),
        'messages': pop_flashes(request),
        'csrf_token': 'standalone-frontend-csrf-token',
    }
    return HttpResponse(render_to_string('accounts/register_saar.html', wrap_ctx(ctx), request=request))


def quick_switch_role_view(request):
    sync_accounts_from_workflow()
    target_u = (request.GET.get('u') or 'admin_affairs').strip()
    next_url = (request.GET.get('next') or '/').strip()
    acc = ACCOUNTS_BY_USER.get(target_u)
    if not acc:
        add_flash(request, f'الحساب ({target_u}) غير موجود.', 'warning')
        return redirect('login')
    sid = request.COOKIES.get('su_fe_sid') or secrets.token_hex(12)
    SESSIONS[sid] = acc['username']
    resp = redirect(next_url or acc.get('home_url', '/'))
    resp.set_cookie('su_fe_sid', sid, httponly=True, samesite='Lax')
    add_flash(
        request,
        f'تم التبديل السريع إلى دور: {acc["full_name"]} ({acc.get("get_role_display", acc["username"])})',
        'info',
        sid=sid,
    )
    return resp


def login_view(request):
    sync_accounts_from_workflow()
    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'forgot_password':
            ident = (request.POST.get('identifier') or '').strip()
            phone = (request.POST.get('phone') or '').strip()
            auth = (request.POST.get('target_authority') or 'ALL').strip()
            note = (request.POST.get('note') or '').strip()
            req_obj = _record_forgot_request(ident, phone, auth, note)
            add_flash(
                request,
                f'تم إرسال رسالة طلب تغيير كلمة المرور من الطالب ({req_obj["student_name"]}) إلى ({req_obj["target_authority_label"]}) برقم مرجعي ({req_obj["ref_code"]}). فور تغييرها ستصبح (123456) وسيصلك إشعار بذلك.',
                'success',
            )
            return render_page(request, 'login')

        if action == 'check_reset_status':
            ident = (request.POST.get('identifier') or '').strip()
            acc = ACCOUNTS_BY_USER.get(ident)
            if acc and acc.get('must_change_password'):
                add_flash(request, 'تمت الموافقة وتغيير كلمة مرورك المؤقتة إلى (123456)؛ سجل دخولك بها الآن.', 'success')
            elif any(r['identifier'] == ident and not r['resolved'] for r in PASSWORD_REQUESTS):
                add_flash(request, 'طلب تغيير كلمة المرور الخاص بك قيد المراجعة حالياً لدى الجهة المختصة.', 'info')
            else:
                add_flash(request, 'لا يوجد طلب تغيير كلمة مرور معلق حالياً لهذا الرقم.', 'info')
            return render_page(request, 'login')

        uname = (request.POST.get('username') or '').strip()
        pw = request.POST.get('password') or ''
        acc = ACCOUNTS_BY_USER.get(uname)
        if acc and (pw == acc['password'] or (pw == '123456' and acc.get('must_change_password'))):
            sid = secrets.token_hex(12)
            SESSIONS[sid] = acc['username']
            target_url = '/accounts/security/' if acc.get('must_change_password') else acc.get('home_url', '/')
            resp = redirect(target_url)
            resp.set_cookie('su_fe_sid', sid, httponly=True, samesite='Lax')
            if acc.get('must_change_password'):
                add_flash(request, 'أنت مسجل الدخول بكلمة المرور الافتراضية المؤقتة (123456)؛ يرجى تعيين كلمة مرور شخصية جديدة.', 'warning', sid=sid)
            else:
                add_flash(request, f'مرحباً بك {acc["full_name"]}', 'success', sid=sid)
            return resp

        add_flash(request, 'الرقم الجامعي / اسم المستخدم أو كلمة المرور غير صحيحة.', 'danger')
    return render_page(request, 'login')


def logout_view(request):
    sid = request.COOKIES.get('su_fe_sid', '')
    SESSIONS.pop(sid, None)
    resp = redirect('login')
    resp.delete_cookie('su_fe_sid')
    return resp


def profile_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admin_affairs')
    if request.method == 'POST':
        act = request.POST.get('action')
        if act == 'change_password':
            cur = request.POST.get('current_password') or ''
            new_pw = request.POST.get('new_password') or ''
            conf = request.POST.get('confirm_password') or ''
            if acc and cur != acc['password']:
                add_flash(request, 'كلمة المرور الحالية غير صحيحة.', 'danger')
            elif len(new_pw) < 6 or new_pw != conf:
                add_flash(request, 'يرجى التأكد من تطابق كلمة المرور الجديدة وألا تقل عن 6 خانات.', 'danger')
            else:
                was_temp = acc.get('must_change_password', False)
                acc['password'] = new_pw
                acc['must_change_password'] = False
                if acc['username'] in hw.STATE['registered_accounts']:
                    hw.STATE['registered_accounts'][acc['username']]['password'] = new_pw
                    hw.STATE['registered_accounts'][acc['username']]['must_change_password'] = False
                    hw.save_runtime_state()
                add_flash(request, 'تم تغيير كلمة المرور وتأمين الحساب بنجاح ✓', 'success')
                if was_temp and acc.get('role') == 'STUDENT':
                    return redirect('student_portal_dashboard')
                return redirect('change_password')
        elif act in {'update_student_profile', 'update_student_guardian'} and acc:
            if request.POST.get('email') is not None:
                acc['email'] = (request.POST.get('email') or '').strip()
            ok, msg = hw.handle_student_service_action(acc['username'], act, request.POST)
            add_flash(request, msg, 'success' if ok else 'warning')
        else:
            if acc:
                for k in ('first_name', 'last_name', 'job_title', 'phone_number', 'email'):
                    if k in request.POST:
                        acc[k] = (request.POST.get(k) or '').strip()
                if acc.get('first_name'):
                    full = f"{acc.get('first_name', '')} {acc.get('last_name', '')}".strip()
                    acc['full_name'] = full
                    acc['get_full_name'] = full
            add_flash(request, 'تم تحديث بيانات الملف الشخصي بنجاح ✓', 'success')
        return redirect('profile')
    return render_page(request, 'profile')


def student_password_requests_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admin_affairs')
    if request.method == 'POST':
        act = request.POST.get('action')
        ident = (request.POST.get('identifier') or '202610001').strip()
        return_q = (request.POST.get('return_q') or '').strip()
        if act == 'reset_student_password':
            target = _reset_password_to_123456(ident, acc)
            tname = target['full_name'] if target else ident
            add_flash(request, f'تم تغيير كلمة مرور الطالب ({tname}) افتراضياً إلى (123456) وإرسال إشعار فوري إلى حساب الطالب بنجاح ✓', 'success')
        elif act == 'dismiss_request':
            title = request.POST.get('notification_title', '')
            for r in PASSWORD_REQUESTS:
                if r['title'] == title:
                    r['resolved'] = True
            add_flash(request, 'تم إغلاق رسالة الطلب وأرشفتها.', 'info')
        return redirect(f'/accounts/student-passwords/?q={return_q}' if return_q else '/accounts/student-passwords/')
    return render_page(request, 'student_password_requests')


# ---------------------------------------------------------------------------
# Sequential Admissions, Integrations & Housing Views
# ---------------------------------------------------------------------------
def saar_lookup_api_view(request):
    uid = (request.GET.get('university_id') or '').strip()
    res = hw.lookup_saar_student(uid, BASE_ACCOUNTS)
    return JsonResponse(res)


def application_detail_view(request, app_id: int):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admissions')
    actor_name = acc.get('full_name', 'لجنة القبول')
    actor_role = acc.get('get_role_display', 'لجنة القبول والمفاضلة')

    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'request_extra_doc':
            ok, msg = hw.staff_request_extra_document(
                app_id=app_id,
                doc_title=request.POST.get('extra_doc_title', ''),
                instructions=request.POST.get('extra_doc_instructions', ''),
                actor_name=actor_name,
                actor_role=actor_role,
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'approve_merit':
            ok, msg = hw.approve_merit_stage(app_id, actor_name, actor_role)
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act in {'resync_saar', 'manual_verify'}:
            app = hw.STATE['applications'].get(str(app_id))
            if app:
                app['academic_snapshot']['is_verified_from_saar'] = True
                hw.save_runtime_state()
            add_flash(request, 'تم تأكيد المطابقة الأكاديمية مع نظام سار بنجاح ✓', 'success')
        return redirect('application_detail', app_id=app_id)

    runtime_app = hw.STATE['applications'].get(str(app_id))
    if runtime_app:
        t_app = hw.build_application_template_obj(runtime_app)
        if t_app.get('gender') == 'أنثى':
            hw.add_audit_entry(actor_name, actor_role, 'اطلاع حساس على ملف ووثائق طالبة', t_app['application_number'], f'معاينة ملف الطالبة {t_app["student_name"]}')
            hw.save_runtime_state()
        return render_page(request, 'application_detail', extra_ctx={
            'application': t_app,
            'gate_status': t_app['gate_status'],
            'can_view_sensitive_contacts': True,
        })
    return render_page(request, 'application_detail')


def verify_document_view(request, doc_id: int):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admissions')
    if request.method == 'POST':
        act = request.POST.get('action', 'approve')
        reason = request.POST.get('reject_reason', '')
        ok, msg, app_id = hw.staff_verify_document(
            doc_id=doc_id,
            action=act,
            reject_reason=reason,
            actor_name=acc.get('full_name', 'لجنة القبول'),
            actor_role=acc.get('get_role_display', 'لجنة القبول والتدقيق'),
        )
        add_flash(request, msg, 'success' if (ok and act == 'approve') else ('warning' if ok else 'danger'))
        if app_id:
            return redirect('application_detail', app_id=app_id)
    return redirect('applications_list')


def upload_document_version_view(request, doc_id: int):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admissions')
    if request.method == 'POST':
        fobj = request.FILES.get('document_file')
        ok, msg, app_id = hw.upload_document_replacement(
            doc_id=doc_id,
            uploaded_file=fobj,
            actor_name=acc.get('full_name', ''),
            is_student=(acc.get('role') == 'STUDENT'),
        )
        add_flash(request, msg, 'success' if ok else 'danger')
        if app_id:
            return redirect('application_detail', app_id=app_id)
    return redirect('applications_list')


def issue_final_admission_view(request, app_id: int):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admissions')
    if request.method == 'POST':
        ok, msg = hw.issue_final_admission_approval(
            app_id=app_id,
            actor_name=acc.get('full_name', 'لجنة القبول'),
            actor_role=acc.get('get_role_display', 'لجنة القبول والمفاضلة'),
        )
        add_flash(request, msg, 'success' if ok else 'danger')
    return redirect('application_detail', app_id=app_id)


def merit_ranking_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admissions')
    if request.method == 'POST':
        bid = request.POST.get('branch_id')
        cnt = hw.run_batch_merit_for_branch(
            int(bid) if bid else None,
            acc.get('full_name', 'لجنة القبول'),
            acc.get('get_role_display', 'لجنة القبول والمفاضلة'),
        )
        if cnt > 0:
            add_flash(request, f'تم تشغيل محرك المفاضلة الآلية بنجاح واعتماد الأهلية المبدئية لـ ({cnt}) طلب مكتمل الوثائق وإحالتهم للفحص الطبي ✓', 'success')
        else:
            add_flash(request, 'تم تحديث ترتيب المفاضلة؛ لا توجد طلبات جديدة مكتملة الوثائق (المرحلة 2) بانتظار المفاضلة حالياً.', 'info')
        return redirect(f'/admissions/merit-ranking/?branch_id={bid or 1}&ranked=1')
    return render_page(request, 'run_merit_ranking')


def hospital_portal_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('hospital_doc')
    if request.method == 'POST':
        app_id = int(request.POST.get('application_id') or 0)
        st = request.POST.get('status') or 'FIT'
        hosp = request.POST.get('hospital_name') or 'مستشفى الكويت الجامعي'
        directive = request.POST.get('accommodation_directive') or ''
        notes = request.POST.get('notes') or ''
        ok, msg = hw.record_medical_decision(
            app_id=app_id,
            med_status=st,
            hospital_name=hosp,
            directive=directive,
            notes=notes,
            doctor_name=acc.get('full_name', 'د. عصام المجاهد'),
        )
        add_flash(request, msg, 'success' if ok else 'danger')
        return redirect('hospital_portal')
    return render_page(request, 'hospital_portal')


def security_portal_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('security_officer')
    if request.method == 'POST':
        app_id = int(request.POST.get('application_id') or 0)
        st = request.POST.get('status') or 'APPROVED'
        notes = request.POST.get('notes') or ''
        ok, msg = hw.record_security_decision(
            app_id=app_id,
            sec_status=st,
            notes=notes,
            officer_name=acc.get('full_name', 'م. ناصر الزبيري'),
        )
        add_flash(request, msg, 'success' if (ok and st == 'APPROVED') else ('warning' if ok else 'danger'))
        return redirect('security_portal')
    return render_page(request, 'security_portal')


def saar_monitor_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('admin_affairs')
    if request.method == 'POST':
        act = request.POST.get('action', '')
        hid = int(request.POST.get('hafitha_id') or 0)
        if act == 'sync_paid':
            ok, msg = hw.confirm_hafitha_payment(
                hid,
                acc.get('full_name', 'مسؤول التكامل المالي'),
                acc.get('get_role_display', 'بوابة مزامنة سار المالية'),
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'upload_exception_receipt':
            ok, msg = hw.upload_hafitha_exception_receipt(
                hid,
                request.FILES.get('receipt_file'),
                request.POST.get('exception_receipt_notes', ''),
                acc.get('full_name', ''),
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        else:
            add_flash(request, 'تم تحديث حالة المزامنة اللحظية مع نظام سار المركزي ✓', 'info')
        return redirect('saar_monitor')
    return render_page(request, 'saar_monitor')


def bed_allocation_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('it_ops')
    if request.method == 'POST':
        act = request.POST.get('action', '')
        raw_beds = RAW_BUNDLE['routes']['bed_allocation']['context'].get('available_beds', [])
        avail_beds = hw.get_enriched_available_beds(raw_beds)

        if act == 'generate_proposal':
            app_id = int(request.POST.get('application_id') or 0)
            ok, msg = hw.generate_bed_proposal(app_id, avail_beds)
            add_flash(request, msg, 'success' if ok else 'warning')
        elif act == 'allocate':
            app_id = int(request.POST.get('application_id') or 0)
            bed_id = int(request.POST.get('bed_id') or 0)
            reason = request.POST.get('override_reason', '')
            ok, msg = hw.allocate_bed_to_app(app_id, bed_id, reason, avail_beds, acc.get('full_name', 'م. ياسر الحميري'))
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'checkin':
            res_id = int(request.POST.get('residency_id') or 0)
            ok, msg = hw.complete_room_checkin(
                residency_id=res_id,
                room_notes=request.POST.get('room_condition_notes', ''),
                item_name=request.POST.get('personal_item_name', ''),
                item_serial=request.POST.get('personal_item_serial', ''),
                supervisor_name=acc.get('full_name', 'أ. عبدالرحمن القوسي'),
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'add_personal_item':
            res_id = int(request.POST.get('residency_id') or 0)
            res = next((r for r in hw.STATE['residencies'] if int(r['id']) == res_id), None)
            if res:
                res['personal_items']['items'].append({
                    'id': secrets.randbelow(90000) + 1000,
                    'item_name': request.POST.get('personal_item_name', ''),
                    'serial_or_description': request.POST.get('personal_item_serial', ''),
                    'is_cleared_for_exit': False,
                })
                hw.save_runtime_state()
            add_flash(request, 'تم تسجيل المتعلق الشخصي للطالب بنجاح ✓', 'success')
        return redirect('bed_allocation')
    return render_page(request, 'bed_allocation')


def make_student_task_view(template_name: str, base_route_key: str = 'student_portal_operations'):
    def _view(request):
        acc = current_account(request) or ACCOUNTS_BY_USER.get('202610001')
        uid = acc.get('username', '202610001')
        if request.method == 'POST':
            act = request.POST.get('action', '')
            if act in {'pay_and_sync_voucher', 'sync_voucher'}:
                hid = int(request.POST.get('hafitha_id') or 0)
                ok, msg = hw.confirm_hafitha_payment(
                    hid,
                    acc.get('full_name', 'الطالب'),
                    'بوابة الطالب الذاتية (سداد ومزامنة سار)',
                    channel_note='سداد إلكتروني عبر تطبيق الكريمي جوال (مرتبط بسار)',
                )
                add_flash(request, msg, 'success' if ok else 'danger')
            elif act == 'upload_exception_receipt':
                hid = int(request.POST.get('hafitha_id') or 0)
                ok, msg = hw.upload_hafitha_exception_receipt(
                    hid,
                    request.FILES.get('receipt_file'),
                    request.POST.get('exception_receipt_notes', ''),
                    acc.get('full_name', 'الطالب'),
                )
                add_flash(request, msg, 'success' if ok else 'danger')
            else:
                ok, msg = hw.handle_student_service_action(uid, act, request.POST)
                add_flash(request, msg, 'success' if ok else 'danger')
            return redirect(request.path)
        return render_page(request, base_route_key, override_template=template_name)
    return _view


def student_clearance_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('202610001')
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'upload_document':
            doc_id = int(request.POST.get('doc_id') or 0)
            fobj = request.FILES.get('document_file')
            ok, msg, _ = hw.upload_document_replacement(
                doc_id=doc_id,
                uploaded_file=fobj,
                actor_name=acc.get('full_name', ''),
                is_student=True,
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act in {'pay_and_sync_voucher', 'sync_voucher'}:
            hid = int(request.POST.get('hafitha_id') or 0)
            ok, msg = hw.confirm_hafitha_payment(
                hid,
                acc.get('full_name', 'الطالب'),
                'بوابة الطالب الذاتية (سداد ومزامنة سار)',
                channel_note='سداد إلكتروني عبر تطبيق الكريمي جوال (مرتبط بسار)',
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'upload_exception_receipt':
            hid = int(request.POST.get('hafitha_id') or 0)
            ok, msg = hw.upload_hafitha_exception_receipt(
                hid,
                request.FILES.get('receipt_file'),
                request.POST.get('exception_receipt_notes', ''),
                acc.get('full_name', 'الطالب'),
            )
            add_flash(request, msg, 'success' if ok else 'danger')
        elif act == 'submit_appeal':
            add_flash(request, 'تم رفع التظلم رسمياً إلى نيابة شؤون الطلاب بنجاح ✓', 'success')
        return redirect('student_portal_clearance')
    return render_page(request, 'student_portal_clearance')


def student_dashboard_view(request):
    acc = current_account(request) or ACCOUNTS_BY_USER.get('202610001')
    if request.method == 'POST':
        act = request.POST.get('action', '')
        uid = acc.get('username', '')
        if act == 'mark_all_notifs_read':
            for n in hw.STATE['student_notifications'].get(uid, []):
                n['is_read'] = True
            hw.save_runtime_state()
            add_flash(request, 'تم تعليم جميع الإشعارات كمقروءة ✓', 'info')
        elif act == 'mark_notif_read':
            nid = int(request.POST.get('notification_id') or 0)
            for n in hw.STATE['student_notifications'].get(uid, []):
                if int(n['id']) == nid:
                    n['is_read'] = True
            hw.save_runtime_state()
        elif act in {'withdraw_application', 'confirm_waitlist_seat', 'decline_waitlist_seat'}:
            ok, msg = hw.handle_student_service_action(uid, act, request.POST)
            add_flash(request, msg, 'info' if act == 'withdraw_application' else ('success' if ok else 'warning'))
        return redirect('student_portal_dashboard')
    return render_page(request, 'student_portal_dashboard')


def serve_document_version_view(request, version_id: int):
    fpath, mime_type, orig_name = hw.get_version_file_path(version_id)
    if fpath and fpath.is_file():
        resp = FileResponse(open(fpath, 'rb'), content_type=mime_type)
        if request.GET.get('inline'):
            resp['Content-Disposition'] = f'inline; filename="{orig_name}"'
        return resp
    svg_path = STATIC_DIR / 'images' / 'sample_document_preview.svg'
    return FileResponse(open(svg_path, 'rb'), content_type='image/svg+xml')


def serve_exception_receipt_view(request, hafitha_id: int):
    app = hw.find_app_by_hafitha(hafitha_id)
    if app and app.get('hafitha_record', {}).get('exception_receipt_ver_id'):
        return serve_document_version_view(request, int(app['hafitha_record']['exception_receipt_ver_id']))
    svg_path = STATIC_DIR / 'images' / 'sample_document_preview.svg'
    return FileResponse(open(svg_path, 'rb'), content_type='image/svg+xml')


def gate_scanner_view(request):
    code = (request.GET.get('code') or request.POST.get('code') or '').strip()
    if request.method == 'POST' and code:
        acc = current_account(request) or ACCOUNTS_BY_USER.get('security_officer')
        hw.add_audit_entry(acc.get('full_name', 'أمن البوابة'), acc.get('get_role_display', 'الحرس الجامعي'), 'تسجيل عبور بوابة السكن', code, 'تم التحقق والسماح بالعبور')
        hw.save_runtime_state()
        add_flash(request, f'تم تسجيل عبور البوابة للرمز ({code}) وتوثيقه زمنياً ✓', 'success')
        return redirect(f'/integrations/gate-check/?code={code}')

    scan_result = None
    if code:
        code_up = code.upper()
        res_match = next(
            (r for r in hw.STATE.get('residencies', [])
             if r.get('student_university_id') == code
             or (r.get('card_record') and r['card_record'].get('card_number', '').upper() == code_up)),
            None,
        )
        if code_up == 'CARD-LOST':
            scan_result = {
                'allowed': False,
                'verdict': 'بطاقة مفقودة / موقوفة — يُمنع الدخول بها',
                'student_name': 'بلاغ فقدان مسجل',
                'university_id': '',
                'location': '',
                'card_status': 'ملغاة بسبب بلاغ فقدان (يرجى التحقق من الهوية)',
            }
        elif code_up.startswith('GATE-'):
            scan_result = {
                'allowed': True,
                'verdict': 'تصريح دخول متأخر سارٍ ومعتمد ✓',
                'student_name': 'طالب مقيم مصرح له',
                'university_id': '202610001',
                'location': 'مبنى الوحدة (أ) — غرفة 101',
                'card_status': 'بطاقة سكن نشطة',
                'permit_info': f'تصريح رقم ({code_up}) سارٍ حتى الساعة 11:30 مساءً',
            }
        elif res_match:
            uid = res_match['student_university_id']
            ops = hw.STATE.get('student_ops', {}).get(uid, {})
            active_leave = next((lv for lv in ops.get('leaves', []) if lv.get('status') in {'APPROVED', 'PENDING'}), None)
            scan_result = {
                'allowed': res_match.get('status') == 'ACTIVE',
                'verdict': 'مقيم نشط — مسموح بالدخول ✓' if res_match.get('status') == 'ACTIVE' else 'إقامة قيد التفعيل (بانتظار استلام الغرفة)',
                'student_name': res_match.get('student_name', ''),
                'university_id': uid,
                'location': f"{res_match['building']['name']} — غرفة {res_match['room']['room_number']} • سرير {res_match['bed']['bed_number']}",
                'card_status': res_match.get('card_record', {}).get('card_number', 'بطاقة سارية'),
                'leave_info': f"{active_leave['leave_type']} حتى {active_leave['end_date']}" if active_leave else '',
            }
        elif code == '202610001':
            scan_result = {
                'allowed': True,
                'verdict': 'مقيم نشط — مسموح بالدخول ✓',
                'student_name': 'أحمد محمد علي الحميري',
                'university_id': '202610001',
                'location': 'مبنى الوحدة (أ) — غرفة 101 • سرير B1',
                'card_status': 'CARD-2026-0001 (نشطة)',
            }
        else:
            saar_st = hw.SAAR_DB.get('students', {}).get(code)
            scan_result = {
                'allowed': False,
                'verdict': 'غير مسكّن حالياً — لا توجد إقامة نشطة',
                'student_name': saar_st['full_name'] if saar_st else 'لم يتم العثور على إقامة مطابقة',
                'university_id': code if saar_st else '',
                'location': '',
                'card_status': 'لا توجد بطاقة سكن فعالة لهذا الرمز',
            }

    return render_page(
        request,
        'security_portal',
        extra_ctx={'scan_query': code, 'scan_result': scan_result},
        override_template='integrations/gate_scanner.html',
    )


def final_admission_view(request):
    raw_apps = hw.STATE.get('applications', {})
    apps = list(raw_apps.values()) if isinstance(raw_apps, dict) else list(raw_apps)
    ready_apps, waiting_apps, finalized_apps = [], [], []
    for a in apps:
        hw.recompute_application_derived(a)
        tpl_app = hw.build_application_template_obj(a)
        st = a.get('status', '')
        gate = a.get('gate_status', {})
        if st in {'FINAL_APPROVED', 'BED_ALLOCATED'}:
            finalized_apps.append(tpl_app)
        elif st in {'REJECTED', 'INELIGIBLE'}:
            continue
        elif gate.get('ready'):
            ready_apps.append(tpl_app)
        else:
            waiting_apps.append(tpl_app)
    return render_page(
        request,
        'applications_list',
        extra_ctx={
            'ready_apps': ready_apps,
            'waiting_apps': waiting_apps,
            'finalized_apps': finalized_apps,
        },
        override_template='admissions/final_admission.html',
    )


def leaves_management_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'approve':
            if request.POST.get('guardian_verified') == '1':
                add_flash(request, 'تم توثيق موافقة ولي الأمر/الوكيل واعتماد الإجازة بنجاح ✓', 'success')
            else:
                add_flash(request, 'تم اعتماد طلب الإجازة بنجاح ✓', 'success')
        elif act == 'reject':
            add_flash(request, 'تم رفض طلب الإجازة وتوثيق السبب ✓', 'warning')
        else:
            add_flash(request, 'تم تنفيذ إجراء الإجازة بنجاح ✓', 'success')
        return redirect('leaves_management')
    return render_page(request, 'leaves_management')


def make_route_view(route_key: str, override_template: str = None):
    def _view(request, *args, **kwargs):
        if request.method == 'POST':
            act = request.POST.get('action', '')
            if act in {'reset_student_password', 'reset_password', 'approve_password_reset'}:
                ident = (request.POST.get('identifier') or '202610001').strip()
                _reset_password_to_123456(ident, current_account(request))
                add_flash(request, 'تم إعادة تعيين كلمة المرور افتراضياً إلى (123456) وإشعار صاحب الحساب بنجاح ✓', 'success')
            else:
                add_flash(request, 'تم تنفيذ وحفظ الإجراء بنجاح ✓', 'success')
            return redirect(request.path)
        return render_page(request, route_key, override_template=override_template)
    return _view


# ---------------------------------------------------------------------------
# Mock REST API (/api/v1/*)
# ---------------------------------------------------------------------------
def _json_body(request) -> dict:
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return {}


def api_health_view(request):
    data = copy.deepcopy(RAW_BUNDLE.get('api_health', {'status': 'ok'}))
    data['mode'] = 'FRONTEND_STANDALONE_SERVER'
    data['saar_students_loaded'] = len(hw.SAAR_DB.get('students', {}))
    return JsonResponse(data)


def api_login_view(request):
    sync_accounts_from_workflow()
    body = _json_body(request)
    uid = (body.get('university_id') or body.get('username') or '202610001').strip()
    pw = body.get('password') or ''
    acc = ACCOUNTS_BY_USER.get(uid)
    if not acc or pw != acc['password']:
        return JsonResponse({'detail': 'الرقم الجامعي أو كلمة المرور غير صحيحة.'}, status=401)
    return JsonResponse({
        'access': 'standalone-jwt-access-' + uid,
        'refresh': 'standalone-jwt-refresh-' + uid,
        'user': {
            'id': acc['id'],
            'username': acc['username'],
            'full_name': acc['full_name'],
            'university_id': acc['username'],
            'roles': acc['roles'],
            'must_change_password': acc.get('must_change_password', False),
        },
    })


def api_forgot_password_view(request):
    sync_accounts_from_workflow()
    if request.method == 'GET':
        uid = (request.GET.get('university_id') or '202610001').strip()
        acc = ACCOUNTS_BY_USER.get(uid)
        is_ready = bool(acc and acc.get('must_change_password'))
        msg = 'تم تغيير كلمة مرورك إلى (123456).' if is_ready else 'طلبك قيد المراجعة لدى الجهة المختصة.'
        return JsonResponse({
            'ok': True,
            'status': 'APPROVED_RESET_TO_DEFAULT' if is_ready else 'PENDING',
            'default_password': '123456' if is_ready else None,
            'notification_message': msg,
        })
    body = _json_body(request)
    req_obj = _record_forgot_request(
        (body.get('university_id') or '202610001').strip(),
        (body.get('phone') or '').strip(),
        (body.get('target_authority') or 'ALL').strip(),
        (body.get('note') or '').strip(),
    )
    return JsonResponse({
        'ok': True,
        'reference_code': req_obj['ref_code'],
        'student_name': req_obj['student_name'],
        'target_authority': req_obj['target_authority'],
        'target_authority_label': req_obj['target_authority_label'],
        'default_password_after_approval': '123456',
        'detail': f'تم إرسال رسالة طلب تغيير كلمة المرور إلى ({req_obj["target_authority_label"]}) برقم مرجعي ({req_obj["ref_code"]}).',
    })


def api_change_password_view(request):
    body = _json_body(request)
    uid = (body.get('university_id') or '202610001').strip()
    acc = ACCOUNTS_BY_USER.get(uid)
    cur = body.get('current_password') or ''
    new_pw = body.get('new_password') or ''
    if acc and cur != acc['password']:
        return JsonResponse({'detail': 'كلمة المرور الحالية غير صحيحة.'}, status=400)
    if len(new_pw) < 6:
        return JsonResponse({'detail': 'يجب ألا تقل كلمة المرور الجديدة عن 6 خانات.'}, status=400)
    if acc:
        acc['password'] = new_pw
        acc['must_change_password'] = False
    return JsonResponse({'ok': True, 'must_change_password': False, 'detail': 'تم تغيير كلمة المرور بنجاح.'})


def api_student_dashboard_view(request):
    payload = copy.deepcopy(RAW_BUNDLE.get('api_student_dashboard', {}))
    return JsonResponse(payload)


def api_generic_ok_view(request, *args, **kwargs):
    return JsonResponse({'ok': True, 'detail': 'تم تنفيذ العملية بنجاح.'})


def serve_static_asset(request, asset_path: str):
    target = (STATIC_DIR / asset_path).resolve()
    if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
        raise Http404('Static asset not found')
    ctype, _ = mimetypes.guess_type(str(target))
    return FileResponse(open(target, 'rb'), content_type=ctype or 'application/octet-stream')


urlpatterns = [
    re_path(r'^static/(?P<asset_path>.*)$', serve_static_asset),
    # API v1 Endpoints
    path('api/v1/health/', api_health_view, name='api_health_ping'),
    path('api/v1/auth/login/', api_login_view, name='api_student_login'),
    path('api/v1/auth/forgot-password/', api_forgot_password_view, name='api_student_forgot_password'),
    path('api/v1/auth/change-password/', api_change_password_view, name='api_student_change_password'),
    path('api/v1/auth/refresh/', api_generic_ok_view, name='api_token_refresh'),
    path('api/v1/student/dashboard/', api_student_dashboard_view, name='api_student_dashboard'),
    path('api/v1/student/saar-preview/', saar_lookup_api_view, name='api_saar_preview'),
    path('api/v1/student/applications/', api_generic_ok_view, name='api_student_application_submit'),
    path('api/v1/student/documents/<int:doc_id>/upload/', api_generic_ok_view, name='api_student_document_upload'),
    path('api/v1/student/vouchers/<int:hafitha_id>/sync/', api_generic_ok_view, name='api_student_voucher_sync'),
    path('api/v1/student/vouchers/<int:hafitha_id>/exception-receipt/', api_generic_ok_view, name='api_student_voucher_receipt'),
    path('api/v1/student/waitlist/<int:entry_id>/respond/', api_generic_ok_view, name='api_student_waitlist_respond'),
    path('api/v1/student/leaves/', api_generic_ok_view, name='api_student_leave_create'),
    path('api/v1/student/late-permits/', api_generic_ok_view, name='api_student_late_permit_create'),
    path('api/v1/student/appeals/', api_generic_ok_view, name='api_student_appeal_create'),
    path('api/v1/student/hosting/', api_generic_ok_view, name='api_student_hosting_create'),
    path('api/v1/student/hosting/approvals/<int:approval_id>/respond/', api_generic_ok_view, name='api_hosting_consent'),
    path('api/v1/student/transfers/', api_generic_ok_view, name='api_student_transfer_create'),
    path('api/v1/student/personal-items/', api_generic_ok_view, name='api_student_personal_item_create'),
    path('api/v1/student/card-loss-report/', api_generic_ok_view, name='api_student_card_loss_report'),
    path('api/v1/student/notifications/<int:notif_id>/read/', api_generic_ok_view, name='api_notification_read'),
    path('api/v1/student/notifications/read-all/', api_generic_ok_view, name='api_notifications_read_all'),
    path('api/v1/student/cancel/<str:kind>/<int:obj_id>/', api_generic_ok_view, name='api_student_cancel_request'),

    # Web Portal Routes
    path('', make_route_view('dashboard'), name='dashboard'),
    path('audit-log/', make_route_view('audit_log'), name='audit_log'),
    path('reports/', make_route_view('reports'), name='reports'),
    path('search/', make_route_view('global_search'), name='global_search'),
    path('notifications/', make_route_view('notifications'), name='notifications'),
    path('accounts/login/', login_view, name='login'),
    path('accounts/register/', register_student_saar_view, name='register_student_saar'),
    path('accounts/quick-switch/', quick_switch_role_view, name='quick_switch_role'),
    path('accounts/logout/', logout_view, name='logout'),
    path('accounts/profile/', profile_view, name='profile'),
    path('accounts/security/', make_route_view('profile', 'accounts/change_password.html'), name='change_password'),
    path('accounts/users/', make_route_view('users_list'), name='users_list'),
    path('accounts/student-passwords/', student_password_requests_view, name='student_password_requests'),
    path('governance/branches-eligibility/', make_route_view('branches_eligibility', 'governance/branches.html'), name='branches_eligibility'),
    path('governance/branches/', make_route_view('branches_eligibility', 'governance/branches.html'), name='branches_list'),
    path('governance/eligibility/', make_route_view('branches_eligibility', 'governance/eligibility_policies.html'), name='eligibility_policies'),
    path('governance/academic-years/', make_route_view('academic_years'), name='academic_years'),
    path('governance/application-periods/', make_route_view('application_periods'), name='application_periods'),
    path('governance/policies/', make_route_view('admission_policies'), name='admission_policies'),
    path('governance/facilities/', make_route_view('facilities', 'governance/buildings.html'), name='facilities'),
    path('governance/buildings/', make_route_view('facilities', 'governance/buildings.html'), name='buildings_list'),
    path('governance/rooms-beds/', make_route_view('facilities', 'governance/rooms_beds.html'), name='rooms_beds_list'),
    path('governance/announcements/', make_route_view('announcements'), name='announcements'),
    path('governance/data-import/', make_route_view('data_import'), name='data_import'),
    path('admissions/applications/', make_route_view('applications_list'), name='applications_list'),
    path('admissions/applications/create/', make_route_view('create_application'), name='create_application'),
    path('admissions/applications/<int:app_id>/', application_detail_view, name='application_detail'),
    path('admissions/applications/<int:app_id>/resolve-saar/', application_detail_view, name='resolve_saar_review'),
    path('admissions/applications/<int:app_id>/final-approve/', issue_final_admission_view, name='issue_final_admission'),
    path('admissions/final-admission/', final_admission_view, name='final_admission'),
    path('admissions/renewals/', make_route_view('renewals'), name='renewals'),
    path('admissions/api/saar-lookup/', saar_lookup_api_view, name='saar_lookup_api'),
    path('admissions/documents/<int:doc_id>/verify/', verify_document_view, name='verify_document'),
    path('admissions/documents/<int:doc_id>/upload/', upload_document_version_view, name='upload_document_version'),
    path('admissions/documents/version/<int:version_id>/download/', serve_document_version_view, name='download_document_version'),
    path('admissions/merit-ranking/', merit_ranking_view, name='run_merit_ranking'),
    path('admissions/waitlist/', make_route_view('waitlist'), name='waitlist'),
    path('integrations/hospital/', hospital_portal_view, name='hospital_portal'),
    path('integrations/security/', security_portal_view, name='security_portal'),
    path('integrations/gate-check/', gate_scanner_view, name='gate_scanner'),
    path('integrations/saar-monitor/', saar_monitor_view, name='saar_monitor'),
    path('integrations/saar-monitor/receipt/<int:hafitha_id>/download/', serve_exception_receipt_view, name='download_exception_receipt'),
    path('integrations/appeals/', make_route_view('appeals_portal'), name='appeals_portal'),
    path('operations/bed-allocation/', bed_allocation_view, name='bed_allocation'),
    path('operations/residencies/', make_route_view('bed_allocation', 'operations/residencies.html'), name='residencies_list'),
    path('operations/guest-hosting/', make_route_view('guest_hosting'), name='guest_hosting'),
    path('operations/housing-cards/', make_route_view('housing_cards'), name='housing_cards'),
    path('operations/housing-cards/themes/', make_route_view('housing_cards', 'operations/card_themes.html'), name='card_themes'),
    path('operations/attendance/', make_route_view('attendance_log'), name='attendance_log'),
    path('operations/leaves-management/', leaves_management_view, name='leaves_management'),
    path('operations/late-permits/', make_route_view('late_permits'), name='late_permits'),
    path('operations/room-transfers/', make_route_view('room_transfers'), name='room_transfers'),
    path('operations/eviction-clearances/', make_route_view('eviction_clearances'), name='eviction_clearances'),
    path('operations/guardian-contacts/', make_route_view('guardian_contacts'), name='guardian_contacts'),
    path('operations/violations-fines/', make_route_view('violations_fines'), name='violations_fines'),
    path('operations/custody/', make_route_view('violations_fines', 'operations/custody_assets.html'), name='custody_assets'),
    path('operations/documents/', make_route_view('document_generator'), name='document_generator'),
    path('operations/housing-cards/theme-api/', api_generic_ok_view, name='card_theme_api'),
    path('operations/housing-cards/<int:card_id>/print/', make_route_view('print_housing_card'), name='print_housing_card'),
    path('student/', student_dashboard_view, name='student_portal_dashboard'),
    path('student/apply/', make_route_view('student_portal_apply'), name='student_portal_apply'),
    path('student/renew/', make_student_task_view('student/renew.html', 'student_portal_apply'), name='student_renew'),
    path('student/clearance/', student_clearance_view, name='student_portal_clearance'),
    path('student/checks/', make_student_task_view('student/checks.html', 'student_portal_clearance'), name='student_checks'),
    path('student/vouchers/', make_student_task_view('student/vouchers.html', 'student_portal_clearance'), name='student_vouchers'),
    path('student/appeals/', make_student_task_view('student/appeals.html', 'student_portal_clearance'), name='student_appeals'),
    path('student/operations/', make_student_task_view('student/operations.html', 'student_portal_operations'), name='student_portal_operations'),
    path('student/card/', make_student_task_view('student/card.html', 'student_portal_operations'), name='student_housing_card'),
    path('student/card-loss/', make_student_task_view('student/card_loss.html', 'student_portal_operations'), name='student_card_loss'),
    path('student/leaves/', make_student_task_view('student/leaves.html', 'student_portal_operations'), name='student_leaves'),
    path('student/late-permits/', make_student_task_view('student/late_permits.html', 'student_portal_operations'), name='student_late_permits'),
    path('student/personal-items/', make_student_task_view('student/personal_items.html', 'student_portal_operations'), name='student_personal_items'),
    path('student/hosting/', make_student_task_view('student/hosting.html', 'student_portal_operations'), name='student_hosting'),
    path('student/transfers/', make_student_task_view('student/transfers.html', 'student_portal_operations'), name='student_transfers'),
    path('student/custody-clearance/', make_student_task_view('student/custody_clearance.html', 'student_portal_operations'), name='student_custody_clearance'),
    path('student/eviction/', make_student_task_view('student/eviction.html', 'student_portal_operations'), name='student_eviction'),
    path('student/attendance/', make_student_task_view('student/attendance.html', 'student_portal_operations'), name='student_attendance_certificates'),
]


application = WSGIHandler()


def main():
    host = os.environ.get('FRONTEND_HOST', '127.0.0.1')
    port = int(os.environ.get('FRONTEND_PORT', '8001'))
    print('=' * 72)
    print(f'  [Sanaa University Housing Portal + SAAR JSON Mock Connected]')
    print(f'  SAAR Registry Loaded: {len(hw.SAAR_DB.get("students", {}))} students')
    print(f'  Open in browser: http://{host}:{port}/accounts/login/')
    print('=' * 72)
    with make_server(host, port, application, server_class=ThreadedWSGIServer) as httpd:
        httpd.serve_forever()


if __name__ == '__main__':
    main()
