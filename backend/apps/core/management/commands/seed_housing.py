"""
Management Command: `python manage.py seed_housing`
Populates SQLite/PostgreSQL with roles, staff users, academic years, branches, facilities,
policies, SAAR sample students across all sequential stages, residencies, leaves, and custody assets.
"""
from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User, UserRole
from apps.admissions.models import Document
from apps.admissions.services import (
    approve_merit_for_application,
    issue_final_admission,
    register_student_via_saar,
    verify_or_reject_document,
)
from apps.clearances.services import (
    confirm_voucher_payment,
    record_medical_exam,
    record_security_decision,
)
from apps.governance.models import (
    AdmissionPolicy,
    Announcement,
    ApplicationPeriod,
    EligibilityPolicy,
    HousingBranch,
    HousingYear,
    HousingYearBranch,
)
from apps.housing.models import Asset, Bed, Building, CardThemeConfig, Floor, Residence, Room
from apps.housing.services import allocate_bed_atomic, complete_room_checkin_atomic
from apps.operations.models import AttendanceRecord, LatePermit, LeaveRequest, LeaveType, ViolationType
from apps.saar.client import load_saar_registry


class Command(BaseCommand):
    help = 'Seed Sanaa University Student Housing database with clean realistic initial records.'

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Roles
        roles_map = {}
        for code, label in Role.Code.choices:
            r, _ = Role.objects.get_or_create(
                code=code,
                defaults={
                    'name': label,
                    'is_external_party': code in {Role.Code.HOSPITAL_STAFF, Role.Code.SECURITY_STAFF},
                },
            )
            roles_map[code] = r

        # 2. Branches
        br_male, _ = HousingBranch.objects.get_or_create(
            code='BR-MALE',
            defaults={'name': 'فرع سكن الطلاب الجامعي', 'branch_type': HousingBranch.BranchType.MALE, 'capacity': 240, 'location': 'الحرم الجامعي الجديد — مذبح'},
        )
        br_female, _ = HousingBranch.objects.get_or_create(
            code='BR-FEMALE',
            defaults={'name': 'فرع سكن الطالبات الجامعي', 'branch_type': HousingBranch.BranchType.FEMALE, 'capacity': 180, 'location': 'الحرم الجامعي القديم — الدائري'},
        )
        HousingBranch.objects.get_or_create(
            code='BR-ORPHANS',
            defaults={'name': 'فرع سكن الأيتام', 'branch_type': HousingBranch.BranchType.ORPHANS, 'capacity': 60, 'is_active': False, 'location': 'الحرم الجامعي'},
        )

        # 3. Academic Years (Previous Closed + Current Open)
        yr_prev, _ = HousingYear.objects.get_or_create(
            name='2025/2026م',
            defaults={
                'status': HousingYear.Status.CLOSED,
                'start_date': date(2025, 9, 1),
                'end_date': date(2026, 6, 30),
                'freshmen_portal_open': False,
                'renewal_portal_open': False,
            },
        )
        yr_cur, _ = HousingYear.objects.get_or_create(
            name='2026/2027م',
            defaults={
                'status': HousingYear.Status.OPEN,
                'start_date': date(2026, 9, 1),
                'end_date': date(2027, 7, 30),
                'freshmen_portal_open': True,
                'renewal_portal_open': True,
                'freshmen_fee_amount': Decimal('15000'),
                'renewal_fee_amount': Decimal('12000'),
            },
        )
        for br in (br_male, br_female):
            HousingYearBranch.objects.get_or_create(
                academic_year=yr_cur,
                branch=br,
                defaults={
                    'total_capacity': br.capacity,
                    'freshmen_capacity': int(br.capacity * 0.6),
                    'renewal_capacity': int(br.capacity * 0.4),
                },
            )

        # 4. Staff Accounts across all 11 staff roles
        staff_specs = [
            ('admin_sys', 'Staff#2026', 'د. فؤاد', 'مرشد', Role.Code.SYS_ADMIN, None, True),
            ('admin_housing', 'Staff#2026', 'أ. امتياز', 'الصمصام', Role.Code.HOUSING_DIRECTOR, None, False),
            ('deputy_housing', 'Staff#2026', 'أ. نبيل', 'الشرعبي', Role.Code.DEPUTY_DIRECTOR, None, False),
            ('admin_affairs', 'Staff#2026', 'د. صادق', 'المخلافي', Role.Code.STUDENT_AFFAIRS, None, False),
            ('reg_officer', 'Staff#2026', 'أ. ماجد', 'الأهنومي', Role.Code.REGISTRATION_STAFF, None, False),
            ('admissions', 'Staff#2026', 'د. سامي', 'الغيلي', Role.Code.ADMISSIONS_COMMITTEE, None, False),
            ('hospital_doc', 'Staff#2026', 'د. عصام', 'المجاهد', Role.Code.HOSPITAL_STAFF, None, False),
            ('security_officer', 'Staff#2026', 'م. ناصر', 'الزبيري', Role.Code.SECURITY_STAFF, None, False),
            ('it_ops', 'Staff#2026', 'م. ياسر', 'الحميري', Role.Code.IT_UNIT, None, False),
            ('branch_male', 'Staff#2026', 'أ. خالد', 'الخزان', Role.Code.BRANCH_MANAGER, br_male, False),
            ('branch_female', 'Staff#2026', 'أ. هدى', 'الشامي', Role.Code.BRANCH_MANAGER, br_female, False),
            ('sup_b1', 'Staff#2026', 'أ. عبدالرحمن', 'القوسي', Role.Code.BUILDING_SUPERVISOR, br_male, False),
        ]
        staff_users = {}
        for uname, pw, fn, ln, rcode, br, is_su in staff_specs:
            u, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'first_name': fn,
                    'last_name': ln,
                    'role': rcode,
                    'job_title': dict(Role.Code.choices).get(rcode, ''),
                    'phone_number': '777100200',
                    'email': f'{uname}@su.edu.ye',
                    'is_staff': True,
                    'is_superuser': is_su,
                },
            )
            if created:
                u.set_password(pw)
                u.save()
            UserRole.objects.get_or_create(
                user=u,
                role=roles_map[rcode],
                defaults={
                    'scope_type': UserRole.ScopeType.BRANCH if br else UserRole.ScopeType.UNIVERSITY,
                    'branch': br,
                    'is_primary': True,
                },
            )
            staff_users[uname] = u

        # 5. Buildings, Floors, Rooms & Beds
        bld_m1, _ = Building.objects.get_or_create(
            code='BLD-M1',
            defaults={'branch': br_male, 'name': 'مبنى الوحدة (أ)', 'floors_count': 3, 'supervisor': staff_users['sup_b1']},
        )
        bld_m2, _ = Building.objects.get_or_create(
            code='BLD-M2',
            defaults={'branch': br_male, 'name': 'مبنى الحكمة (ب)', 'floors_count': 3, 'supervisor': staff_users['sup_b1']},
        )
        bld_f1, _ = Building.objects.get_or_create(
            code='BLD-F1',
            defaults={'branch': br_female, 'name': 'مبنى بلقيس للطالبات (أ)', 'floors_count': 3, 'supervisor': staff_users['branch_female']},
        )
        UserRole.objects.filter(user=staff_users['sup_b1']).update(scope_type=UserRole.ScopeType.BUILDING, building=bld_m1)

        for bldg in (bld_m1, bld_m2, bld_f1):
            for fn in range(1, 3):
                fl, _ = Floor.objects.get_or_create(building=bldg, floor_number=fn, defaults={'name': f'الطابق {fn}'})
                for ri in range(1, 4):
                    rno = f'{fn}0{ri}'
                    rm, _ = Room.objects.get_or_create(building=bldg, room_number=rno, defaults={'floor': fl, 'capacity': 4})
                    for bi in range(1, 5):
                        Bed.objects.get_or_create(room=rm, bed_number=f'B{bi}')

        # 6. Policies, Periods, Lookups & Announcements
        for br in (br_male, br_female):
            EligibilityPolicy.objects.get_or_create(
                academic_year=yr_cur,
                branch=br,
                version=1,
                defaults={'is_frozen': True, 'min_gpa': Decimal('65.00'), 'created_by': staff_users['admin_housing']},
            )
            AdmissionPolicy.objects.get_or_create(
                academic_year=yr_cur,
                branch=br,
                version=1,
                defaults={'is_frozen': True, 'created_by': staff_users['admin_housing']},
            )

        ApplicationPeriod.objects.get_or_create(
            academic_year=yr_cur,
            title='فترة تقديم الطلاب المستجدين — الدفعة الرئيسية',
            defaults={
                'target_audience': ApplicationPeriod.Audience.FRESHMEN,
                'start_date': date(2026, 9, 1),
                'end_date': date(2027, 7, 30),
                'status': ApplicationPeriod.Status.ACTIVE,
                'created_by': staff_users['admin_housing'],
            },
        )
        ApplicationPeriod.objects.get_or_create(
            academic_year=yr_cur,
            title='فترة تجديد التسكين السنوي للقدامى',
            defaults={
                'target_audience': ApplicationPeriod.Audience.RENEWAL,
                'start_date': date(2026, 9, 1),
                'end_date': date(2027, 7, 30),
                'status': ApplicationPeriod.Status.ACTIVE,
                'created_by': staff_users['admin_housing'],
            },
        )

        LeaveType.objects.get_or_create(code='WEEKEND', defaults={'name': 'إجازة نهاية أسبوع', 'max_days': 4})
        LeaveType.objects.get_or_create(code='FAMILY', defaults={'name': 'إجازة عائلية / سفر للمحافظة', 'max_days': 14})
        LeaveType.objects.get_or_create(code='MEDICAL', defaults={'name': 'إجازة مرضية موثقة', 'max_days': 21})

        ViolationType.objects.get_or_create(code='LATE_NO_PERMIT', defaults={'name': 'تأخر عن موعد إغلاق البوابة بدون تصريح', 'severity': 'LOW', 'default_fine_amount': Decimal('1500')})
        ViolationType.objects.get_or_create(code='HEATER_USE', defaults={'name': 'استخدام سخان كهربائي غير مصرح داخل الغرفة', 'severity': 'MEDIUM', 'default_fine_amount': Decimal('3000')})
        ViolationType.objects.get_or_create(code='ASSET_DAMAGE', defaults={'name': 'إتلاف عهدة أو أثاث سكني', 'severity': 'HIGH', 'default_fine_amount': Decimal('5000')})

        CardThemeConfig.objects.get_or_create(id=1, defaults={'active_theme': 'SANAA_EMERALD'})

        Announcement.objects.get_or_create(
            title='فتح بوابة القبول والتجديد للعام السكني 2026/2027م',
            defaults={
                'content': 'تعلن الإدارة العامة للإسكان الجامعي بجامعة صنعاء عن استقبال طلبات التسكين الإلكتروني عبر الربط المباشر مع نظام سار الأكاديمي.',
                'priority': True,
                'created_by': staff_users['admin_housing'],
            },
        )

        # 7. Seed Realistic Students & Full Workflow Progress in SQLite
        reg = load_saar_registry().get('students', {})
        cs_uids = [k for k, v in reg.items() if v.get('source') == 'excel_cs_level4'][:4]
        fem_uids = [k for k, v in reg.items() if v.get('is_female')][:2]

        # Ensure demo active resident account 202610001 exists in DB
        if not User.objects.filter(username='202610001').exists():
            # Inject 202610001 into SAAR runtime cache if not in JSON
            reg.setdefault('202610001', {
                'university_id': '202610001',
                'national_id': '01010099881',
                'full_name': 'أحمد محمد علي الحميري',
                'gender': 'ذكر',
                'is_female': False,
                'college': 'كلية الحاسوب وتكنولوجيا المعلومات',
                'department': 'علوم الحاسوب',
                'major': 'علوم الحاسوب',
                'level': 'المستوى الرابع',
                'gpa': 89.5,
                'study_system': 'GENERAL',
                'enrollment_status': 'مقيد منتظم',
                'governorate': 'تعز',
                'phone': '777123456',
            })
            ok, app_no, u1 = register_student_via_saar(
                '202610001',
                'Student#2026',
                {'phone': '777123456', 'governorate': 'تعز', 'address': 'تعز - الحوبان', 'guardian_name': 'محمد علي الحميري', 'guardian_phone': '777000111'},
                {},
            )
            if ok and u1:
                app1 = u1.student_profile.applications.first()
                for d in app1.documents.all():
                    verify_or_reject_document(d, 'approve', actor=staff_users['reg_officer'])
                approve_merit_for_application(app1, actor=staff_users['admissions'])
                record_medical_exam(app1, 'FIT', 'مستشفى الكويت الجامعي', actor=staff_users['hospital_doc'])
                record_security_decision(app1, 'APPROVED', 'مستوفٍ أمنياً', actor=staff_users['security_officer'])
                confirm_voucher_payment(app1.hafitha_record, actor=staff_users['admin_affairs'])
                issue_final_admission(app1, actor=staff_users['admissions'])
                bed1 = Bed.objects.filter(room__building=bld_m1, status=Bed.Status.AVAILABLE).first()
                allocate_bed_atomic(app1, bed1, actor=staff_users['it_ops'])
                res1 = Residence.objects.get(application=app1)
                complete_room_checkin_atomic(res1, actor=staff_users['sup_b1'])
                Asset.objects.get_or_create(
                    item_code='AST-M1-101',
                    defaults={'building': bld_m1, 'room': res1.room, 'student': res1.student, 'residency': res1, 'item_name': 'مرتبة طبية وخزانة حديدية'},
                )
                AttendanceRecord.objects.get_or_create(
                    residency=res1,
                    date=timezone.localdate(),
                    defaults={'student': res1.student, 'building': bld_m1, 'status': AttendanceRecord.Status.PRESENT, 'supervisor': staff_users['sup_b1']},
                )
                LatePermit.objects.get_or_create(
                    qr_token='GATE-2026A1',
                    defaults={
                        'residency': res1,
                        'student': res1.student,
                        'branch': br_male,
                        'building': bld_m1,
                        'permit_date': timezone.localdate(),
                        'expected_return_time': '23:30',
                        'reason': 'مناقشة مشروع التخرج بالكلية',
                        'status': LatePermit.Status.APPROVED,
                        'approved_by': staff_users['branch_male'],
                    },
                )

        # Seed real CS Level 4 students across sequential stages so every queue page has real DB records!
        stage_targets = list(zip(cs_uids, ['STAGE2_DOCS', 'STAGE4_MEDICAL', 'STAGE5_SECURITY', 'STAGE7_FINAL_READY']))
        for uid, stage_goal in stage_targets:
            if User.objects.filter(username=uid).exists():
                continue
            ok, _, su = register_student_via_saar(uid, 'Student#2026', {'governorate': 'إب', 'phone': '777333444'}, {})
            if not ok or not su:
                continue
            app = su.student_profile.applications.first()
            if stage_goal == 'STAGE2_DOCS':
                continue
            for d in app.documents.all():
                verify_or_reject_document(d, 'approve', actor=staff_users['reg_officer'])
            approve_merit_for_application(app, actor=staff_users['admissions'])
            if stage_goal == 'STAGE4_MEDICAL':
                continue
            record_medical_exam(app, 'FIT', 'مستشفى الكويت الجامعي', actor=staff_users['hospital_doc'])
            if stage_goal == 'STAGE5_SECURITY':
                continue
            record_security_decision(app, 'APPROVED', 'مستوفٍ', actor=staff_users['security_officer'])
            confirm_voucher_payment(app.hafitha_record, actor=staff_users['admin_affairs'])

        # Seed a female resident with a pending leave requiring guardian verification (UC #32 & Fig 8!)
        if fem_uids and not User.objects.filter(username=fem_uids[0]).exists():
            f_uid = fem_uids[0]
            ok, _, fu = register_student_via_saar(
                f_uid,
                'Student#2026',
                {'governorate': 'تعز', 'phone': '777555666', 'guardian_name': 'علي عبدالله الشامي', 'guardian_phone': '777888999'},
                {},
            )
            if ok and fu:
                fapp = fu.student_profile.applications.first()
                for d in fapp.documents.all():
                    verify_or_reject_document(d, 'approve', actor=staff_users['reg_officer'])
                approve_merit_for_application(fapp, actor=staff_users['admissions'])
                record_medical_exam(fapp, 'FIT', 'مستشفى الكويت الجامعي', actor=staff_users['hospital_doc'])
                record_security_decision(fapp, 'APPROVED', 'مستوفية', actor=staff_users['security_officer'])
                confirm_voucher_payment(fapp.hafitha_record, actor=staff_users['admin_affairs'])
                issue_final_admission(fapp, actor=staff_users['admissions'])
                fbed = Bed.objects.filter(room__building=bld_f1, status=Bed.Status.AVAILABLE).first()
                allocate_bed_atomic(fapp, fbed, actor=staff_users['it_ops'])
                fres = Residence.objects.get(application=fapp)
                complete_room_checkin_atomic(fres, actor=staff_users['branch_female'])
                LeaveRequest.objects.create(
                    residency=fres,
                    student=fres.student,
                    branch=br_female,
                    leave_type='إجازة زيارة عائلية',
                    start_date=timezone.localdate(),
                    end_date=timezone.localdate() + timezone.timedelta(days=3),
                    destination='تعز — منزل الأسرة',
                    emergency_contact_phone='777888999',
                    reason='زيارة الأسرة نهاية الأسبوع',
                    guardian_verified=False,
                    status=LeaveRequest.Status.PENDING,
                )

        self.stdout.write(self.style.SUCCESS('SUCCESSFULLY SEEDED SQLITE DATABASE WITH ROLES, FACILITIES, POLICIES, AND WORKFLOW RECORDS!'))
