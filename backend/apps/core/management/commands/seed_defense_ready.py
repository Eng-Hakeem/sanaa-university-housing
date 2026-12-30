"""
Idempotent Defense-Readiness Seeder (`py backend/manage.py seed_defense_ready`).
Ensures every single operational, integration, clearance, report, gate-scanner,
and document-generator screen has rich, realistic live records for graduation defense demos.
"""
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import PasswordResetRequest, User
from apps.admissions.models import Document, HousingApplication
from apps.clearances.models import Appeal, MedicalExamination, PaymentVoucher, SecurityApproval
from apps.core.models import IssuedOfficialDocument
from apps.governance.models import Announcement, HousingBranch, HousingYear
from apps.housing.models import Asset, Bed, Building, HousingCard, Residence
from apps.housing.services import allocate_bed_atomic
from apps.operations.models import (
    AttendanceRecord,
    EvictionClearance,
    GuardianSummons,
    GuestHostingRequest,
    LatePermit,
    LeaveRequest,
    LeaveType,
    StudentPersonalItem,
    TransferRequest,
    Violation,
    ViolationType,
)


class Command(BaseCommand):
    help = 'Seeds realistic records across all daily operations, clearances, gate scanner, and reports for graduation defense.'

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()
        year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
        admin_u = User.objects.filter(username='admin_housing').first()
        doc_u = User.objects.filter(username='hospital_doc').first() or admin_u
        sec_u = User.objects.filter(username='security_officer').first() or admin_u
        sup_u = User.objects.filter(username='sup_b1').first() or admin_u

        male_br = HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.MALE).first()
        fem_br = HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.FEMALE).first()

        # 1. Advance slices of MERIT_APPROVED applications so every pipeline stage (4, 5, 6, 7, 8-pending) is populated
        merit_apps = list(
            HousingApplication.objects.filter(
                academic_year=year,
                branch=male_br,
                status=HousingApplication.Status.MERIT_APPROVED,
            )
            .select_related('student', 'branch', 'academic_year')
            .order_by('id')[10:42]
        )

        # Ensure docs on these showcase applications are APPROVED (including any post-merit RESIDENCE_CERT)
        for app in merit_apps:
            app.documents.update(status=Document.Status.APPROVED, reject_reason='')

        def _ensure_med(application):
            if not application.medical_exams.filter(is_current=True).exists():
                MedicalExamination.objects.create(
                    application=application,
                    status=MedicalExamination.Status.FIT,
                    hospital_name='مستشفى الكويت الجامعي',
                    doctor_name='د. عصام المجاهد',
                    notes='لائق صحياً وخالٍ من الأمراض المعدية',
                    is_current=True,
                    recorded_by=doc_u,
                )

        def _ensure_sec(application):
            if not application.security_approvals.filter(is_current=True).exists():
                SecurityApproval.objects.create(
                    application=application,
                    status=SecurityApproval.Status.APPROVED,
                    officer_name='م. ناصر الزبيري',
                    reason_and_notes='تم التحقق الأمني ومطابقة إفادة السكن المعتمدة.',
                    is_current=True,
                    recorded_by=sec_u,
                )

        def _ensure_voucher(application, paid=False):
            v = application.vouchers.first()
            if not v:
                v = PaymentVoucher.objects.create(
                    application=application,
                    voucher_purpose=PaymentVoucher.Purpose.FRESHMAN_FEE,
                    hafitha_number=f'HAF-2026-{application.id:05d}',
                    amount=Decimal('15000.00'),
                    status=PaymentVoucher.Status.PAID if paid else PaymentVoucher.Status.UNPAID,
                    payment_channel='بنك الكريمي — ربط سار الإلكتروني' if paid else '',
                    saar_transaction_ref=f'SAAR-TX-{application.id:05d}' if paid else '',
                    expires_at=now + timedelta(days=3),
                    paid_at=now if paid else None,
                )
            elif paid and v.status != PaymentVoucher.Status.PAID:
                v.status = PaymentVoucher.Status.PAID
                v.payment_channel = 'بنك الكريمي — ربط سار الإلكتروني'
                v.saar_transaction_ref = f'SAAR-TX-{application.id:05d}'
                v.paid_at = now
                v.save()
            return v

        # Slice A (8 apps): SECURITY_PENDING (passed medical, waiting for Security Officer)
        for app in merit_apps[0:8]:
            _ensure_med(app)
            app.status = HousingApplication.Status.SECURITY_PENDING
            app.save(update_fields=['status'])

        # Slice B (8 apps): PAYMENT_PENDING (passed medical & security, unpaid SAAR voucher)
        for app in merit_apps[8:16]:
            _ensure_med(app)
            _ensure_sec(app)
            _ensure_voucher(app, paid=False)
            app.status = HousingApplication.Status.PAYMENT_PENDING
            app.save(update_fields=['status'])

        # Slice C (6 apps): READY_FOR_FINAL (voucher paid, ready for Final Admission button)
        for app in merit_apps[16:22]:
            _ensure_med(app)
            _ensure_sec(app)
            _ensure_voucher(app, paid=True)
            app.status = HousingApplication.Status.READY_FOR_FINAL
            app.save(update_fields=['status'])

        # Slice D (6 apps): FINAL_APPROVED (ready for Bed Allocation & Official Final Acceptance Certificate!)
        for app in merit_apps[22:28]:
            _ensure_med(app)
            _ensure_sec(app)
            _ensure_voucher(app, paid=True)
            app.status = HousingApplication.Status.FINAL_APPROVED
            app.save(update_fields=['status'])

        # Slice E (4 apps): BED_ALLOCATED with PENDING_CHECKIN residency (waiting for Room Key Handover!)
        if Residence.objects.filter(status=Residence.Status.PENDING_CHECKIN).count() < 3:
            for app in merit_apps[28:32]:
                if Residence.objects.filter(student=app.student).exists():
                    continue
                _ensure_med(app)
                _ensure_sec(app)
                _ensure_voucher(app, paid=True)
                app.status = HousingApplication.Status.FINAL_APPROVED
                app.save(update_fields=['status'])
                free_bed = Bed.objects.filter(room__building__branch=app.branch, status=Bed.Status.AVAILABLE).first()
                if free_bed:
                    allocate_bed_atomic(app, free_bed, override_reason='تخصيص جاهز لتجربة تسليم المفتاح', actor=admin_u)

        # 2. Active Residencies for Daily Operations & Gate Scanner Quick Demos (`202610001`, `GATE-OK`, `CARD-LOST`)
        active_male_res = list(
            Residence.objects.filter(branch=male_br, status=Residence.Status.ACTIVE)
            .select_related('student', 'building', 'room', 'bed', 'branch')
            .order_by('id')[:20]
        )
        active_fem_res = list(
            Residence.objects.filter(branch=fem_br, status=Residence.Status.ACTIVE)
            .select_related('student', 'building', 'room', 'bed', 'branch')
            .order_by('id')[:10]
        ) if fem_br else []

        demo_res = Residence.objects.filter(student__university_id='202610001').select_related('student', 'building', 'room', 'branch').first()
        if not demo_res and active_male_res:
            demo_res = active_male_res[0]

        if demo_res:
            LatePermit.objects.update_or_create(
                qr_token='GATE-OK',
                defaults={
                    'residency': demo_res,
                    'student': demo_res.student,
                    'branch': demo_res.branch,
                    'building': demo_res.building,
                    'permit_date': today,
                    'expected_return_time': '23:30',
                    'reason': 'مختبر مشروع التخرج المسائي بكلية الحاسوب',
                    'status': LatePermit.Status.APPROVED,
                    'approved_by': sup_u,
                },
            )
            StudentPersonalItem.objects.get_or_create(
                residency=demo_res,
                item_name='جهاز لابتوب محمول Dell Latitude',
                defaults={'serial_or_description': 'SN-DL-2026-8841', 'is_cleared_for_exit': True, 'recorded_by': sup_u},
            )

        if len(active_male_res) > 2:
            lost_res = active_male_res[2]
            HousingCard.objects.update_or_create(
                card_number='CARD-LOST',
                defaults={
                    'residency': lost_res,
                    'student_barcode': lost_res.student.university_id,
                    'status': HousingCard.Status.LOST,
                    'cancellation_reason': 'بلاغ فقدان رسمي — بطاقة موقوفة أمنياً على البوابة',
                    'cancelled_at': now,
                    'issued_by': admin_u,
                },
            )

        # 3. Custody Assets (`Asset`) — 36 items across rooms & warehouse
        if Asset.objects.count() < 20:
            asset_templates = [
                ('سرير حديدي مفرد مع مرتبة طبية', 'أثاث غرفة'),
                ('دولاب ملابس معدني بقفل', 'أثاث غرفة'),
                ('مكتب دراسي خشبي مع كرسي', 'أثاث دراسي'),
            ]
            seq = 101
            for res in (active_male_res[:8] + active_fem_res[:4]):
                for item_name, cat in asset_templates[:2]:
                    code = f'AST-2026-{seq:04d}'
                    seq += 1
                    Asset.objects.get_or_create(
                        item_code=code,
                        defaults={
                            'building': res.building,
                            'room': res.room,
                            'student': res.student,
                            'residency': res,
                            'item_name': item_name,
                            'category': cat,
                            'condition': 'جيدة جداً',
                            'status': Asset.Status.ASSIGNED_STUDENT,
                        },
                    )
            first_bldg = Building.objects.first()
            if first_bldg:
                for i in range(1, 7):
                    Asset.objects.get_or_create(
                        item_code=f'AST-STORE-{i:03d}',
                        defaults={
                            'building': first_bldg,
                            'item_name': 'مرتبة طبية احتياطية جديدة' if i <= 4 else 'كرسي دراسي بحاجة لصيانة',
                            'category': 'مخزون المبنى',
                            'condition': 'جديدة' if i <= 4 else 'بحاجة لصيانة',
                            'status': Asset.Status.IN_STORE if i <= 4 else Asset.Status.DAMAGED,
                        },
                    )

        # 4. Additional Late Permits & Leaves (Male + Female Mahram-verified)
        lt = LeaveType.objects.first()
        if LatePermit.objects.count() < 6:
            for idx, res in enumerate(active_male_res[3:8], start=1):
                LatePermit.objects.get_or_create(
                    qr_token=f'GATE-2026-{idx:03d}',
                    defaults={
                        'residency': res,
                        'student': res.student,
                        'branch': res.branch,
                        'building': res.building,
                        'permit_date': today,
                        'expected_return_time': '22:45',
                        'reason': 'مناوبة سريرية / تكليف أكاديمي مسائي',
                        'status': LatePermit.Status.PENDING if idx <= 2 else LatePermit.Status.APPROVED,
                        'approved_by': None if idx <= 2 else sup_u,
                    },
                )

        if LeaveRequest.objects.count() < 6:
            for idx, res in enumerate(active_male_res[4:8], start=1):
                LeaveRequest.objects.create(
                    residency=res,
                    student=res.student,
                    branch=res.branch,
                    leave_type_ref=lt,
                    leave_type=lt.name if lt else 'إجازة سفر للمحافظة',
                    start_date=today,
                    end_date=today + timedelta(days=3),
                    destination=res.student.governorate,
                    emergency_contact_phone=res.student.phone or '777111222',
                    reason='زيارة عائلية لنهاية الأسبوع',
                    status=LeaveRequest.Status.PENDING if idx == 1 else LeaveRequest.Status.APPROVED,
                    approved_by=None if idx == 1 else admin_u,
                )
            for idx, res in enumerate(active_fem_res[:3], start=1):
                LeaveRequest.objects.create(
                    residency=res,
                    student=res.student,
                    branch=res.branch,
                    leave_type_ref=lt,
                    leave_type='إجازة عائلية بموافقة ولي الأمر',
                    start_date=today,
                    end_date=today + timedelta(days=2),
                    destination=res.student.governorate,
                    emergency_contact_phone=res.student.phone or '771222333',
                    reason='زيارة الأسرة | المحرم المرافق: والد الطالبة (أب)',
                    guardian_verified=(idx > 1),
                    guardian_verification_note='تم الاتصال الهاتفي بولي الأمر وتوثيق الموافقة' if idx > 1 else '',
                    status=LeaveRequest.Status.PENDING if idx == 1 else LeaveRequest.Status.APPROVED,
                )

        # 5. Room Transfer Requests (`TransferRequest`) & Guest Hosting (`GuestHostingRequest`)
        if TransferRequest.objects.count() < 4 and len(active_male_res) > 10:
            avail_beds = list(Bed.objects.filter(room__building__branch=male_br, status=Bed.Status.AVAILABLE).select_related('room__building')[:4])
            for idx, (res, t_bed) in enumerate(zip(active_male_res[8:12], avail_beds)):
                TransferRequest.objects.create(
                    residency=res,
                    source_building=res.building,
                    source_room=res.room,
                    source_bed=res.bed,
                    target_building=t_bed.room.building,
                    target_room=t_bed.room,
                    target_bed=t_bed,
                    reason='الرغبة في السكن بجوار زملاء نفس الكلية والتخصص',
                    status=TransferRequest.Status.PENDING,
                    requested_by=admin_u,
                )

        if GuestHostingRequest.objects.count() < 4 and len(active_male_res) > 6:
            guests_sample = [
                ('صهيب عبدالرحمن المقطري', '26160044', '774112233', 'مراجعة جماعية لاختبارات منتصف الفصل'),
                ('معاذ طارق الأكوع', '26150088', '773445566', 'حضور مناقشة علمية في الجامعة لمدة يومين'),
            ]
            for idx, (g_name, g_uid, g_ph, just) in enumerate(guests_sample):
                host_r = active_male_res[5 + idx]
                GuestHostingRequest.objects.create(
                    academic_year=year,
                    branch=host_r.branch,
                    host_residency=host_r,
                    room=host_r.room,
                    guest_full_name=g_name,
                    guest_university_id=g_uid,
                    guest_phone=g_ph,
                    justification=just,
                    status=GuestHostingRequest.Status.PENDING_ADMIN if idx == 0 else GuestHostingRequest.Status.APPROVED,
                )
            if active_fem_res:
                f_host = active_fem_res[0]
                GuestHostingRequest.objects.create(
                    academic_year=year,
                    branch=f_host.branch,
                    host_residency=f_host,
                    room=f_host.room,
                    guest_full_name='بلقيس عبدالرحمن محمد الأهدل',
                    guest_university_id='26160201',
                    guest_phone='775889900',
                    justification='طالبة مقيدة بكلية الحاسوب — مبيت دراسي بموافقة إدارة فرع الطالبات',
                    status=GuestHostingRequest.Status.PENDING_ADMIN,
                )

        # 6. Violations & Fines (`Violation`)
        if Violation.objects.count() < 6:
            vtypes = list(ViolationType.objects.all())
            vt_default = vtypes[0] if vtypes else None
            vio_specs = [
                ('تأخر متكرر بعد موعد إغلاق البوابة المسائية بدون تصريح', Decimal('1500.00'), Violation.SettlementStatus.UNSETTLED),
                ('استخدام سخان كهربائي عالي الاستهلاك داخل الغرفة بالمخالفة للتعليمات', Decimal('3000.00'), Violation.SettlementStatus.SETTLED),
                ('إزعاج متكرر بعد ساعات الهدوء والمذاكرة الليلية', Decimal('1000.00'), Violation.SettlementStatus.NO_FINE),
                ('إتلاف قفل خزانة الغرفة السكنية', Decimal('4000.00'), Violation.SettlementStatus.UNSETTLED),
                ('تأخر عن موعد البوابة دون إشعار مسبق', Decimal('1500.00'), Violation.SettlementStatus.SETTLED),
            ]
            for idx, (desc, amt, st_code) in enumerate(vio_specs):
                res = active_male_res[10 + idx] if len(active_male_res) > 10 + idx else active_male_res[0]
                Violation.objects.create(
                    residency=res,
                    student=res.student,
                    branch=res.branch,
                    building=res.building,
                    violation_type_ref=vt_default,
                    violation_type=desc[:80],
                    description=desc,
                    fine_amount=amt,
                    settlement_status=st_code,
                    reported_by=sup_u,
                    approved_by=admin_u,
                    settled_by=admin_u if st_code == Violation.SettlementStatus.SETTLED else None,
                    settled_at=now if st_code == Violation.SettlementStatus.SETTLED else None,
                )

        # 7. Appeals (`Appeal`) across Eligibility, Documents, Merit Capacity, and Violation
        if Appeal.objects.count() < 5:
            inelig_app = HousingApplication.objects.filter(academic_year=year, status=HousingApplication.Status.INELIGIBLE).select_related('student').first()
            cap_rej_apps = list(HousingApplication.objects.filter(academic_year=year, status=HousingApplication.Status.REJECTED).select_related('student')[:3])
            if inelig_app:
                Appeal.objects.create(
                    academic_year=year,
                    student=inelig_app.student,
                    application=inelig_app,
                    appeal_type=Appeal.AppealType.ELIGIBILITY,
                    student_statement='أرفق إفادة رسمية تثبت انتقال أسرتي بالكامل خارج أمانة العاصمة وعدم وجود أي قريب درجة أولى مقيم في صنعاء.',
                    status=Appeal.Status.PENDING,
                )
            for idx, rapp in enumerate(cap_rej_apps):
                Appeal.objects.create(
                    academic_year=year,
                    student=rapp.student,
                    application=rapp,
                    appeal_type=Appeal.AppealType.DOCUMENTS if idx == 0 else Appeal.AppealType.MERIT,
                    student_statement=(
                        'تم رفع صورة واضحة ومعتمدة للبطاقة الشخصية أرجو إعادة تدقيقها.'
                        if idx == 0
                        else 'ألتمس مراجعة نقاط الأولوية الاجتماعية لظروف الاغتراب والحاجة الماسة للسكن.'
                    ),
                    status=Appeal.Status.PENDING if idx < 2 else Appeal.Status.REJECTED,
                    decision_reason='' if idx < 2 else 'تمت مراجعة النقاط وتبين صحة الاحتساب الآلي وعدم توفر شاغر إضافي حالياً.',
                    decided_by=None if idx < 2 else admin_u,
                    decided_at=None if idx < 2 else now,
                )

        # 8. Eviction Clearances, Official Documents, Announcements, and Password Reset Requests
        if EvictionClearance.objects.count() < 2 and len(active_male_res) > 16:
            EvictionClearance.objects.get_or_create(
                certificate_number='SU-CLR-2026-0101',
                defaults={
                    'residency': active_male_res[16],
                    'eviction_type': EvictionClearance.EvictionType.VOLUNTARY,
                    'keys_returned': False,
                    'custody_intact': True,
                    'fines_settled': True,
                    'status': EvictionClearance.Status.PENDING,
                    'inspection_notes': 'طلب إخلاء طرف طوعي بانتظار استلام مفتاح الغرفة من المشرف',
                    'inspector': sup_u,
                },
            )

        if IssuedOfficialDocument.objects.count() < 2 and demo_res:
            IssuedOfficialDocument.objects.get_or_create(
                reference_number='SU-DOC-2026-0001',
                defaults={
                    'doc_category': 'housing_form',
                    'student': demo_res.student,
                    'residency': demo_res,
                    'issued_by': admin_u,
                },
            )

        if GuardianSummons.objects.count() < 2 and len(active_male_res) > 3:
            for idx, res in enumerate(active_male_res[:2]):
                g = res.student.guardians.first()
                GuardianSummons.objects.create(
                    residency=res,
                    student=res.student,
                    branch=res.branch,
                    guardian_name=g.full_name if g else f'ولي أمر {res.student.full_name}',
                    guardian_phone=g.phone if g else '777001122',
                    reason=GuardianSummons.Reason.REPEATED_ABSENCE if idx == 0 else GuardianSummons.Reason.LEAVE_CONFIRMATION,
                    summons_date=today,
                    summary='تواصل رسمي مع ولي الأمر بشأن متابعة الانضباط والحضور السكني.',
                    logged_by=admin_u,
                )

        if Announcement.objects.count() < 3:
            Announcement.objects.get_or_create(
                title='إعلان نتائج المفاضلة الرسمية ومهلة الفحص الطبي بمستشفى الجامعة',
                defaults={
                    'content': 'تعلن الإدارة العامة للإسكان الجامعي عن اعتماد نتائج المفاضلة الرسمية، وعلى الطلاب المقبولين مبدئياً مراجعة مستشفى الكويت الجامعي خلال 5 أيام.',
                    'target_scope': Announcement.Scope.ALL,
                    'priority': True,
                    'status': Announcement.Status.PUBLISHED,
                    'created_by': admin_u,
                },
            )
            Announcement.objects.get_or_create(
                title='ضوابط التصاريح المسائية ومواعيد بوابات السكن الجامعي',
                defaults={
                    'content': 'يرجى الالتزام بمواعيد إغلاق البوابات الرسمية واستخراج تصريح التأخر الإلكتروني المسبق عبر بوابة الطالب عند وجود محاضرات أو معامل مسائية.',
                    'target_scope': Announcement.Scope.ALL,
                    'priority': False,
                    'status': Announcement.Status.PUBLISHED,
                    'created_by': admin_u,
                },
            )

        if PasswordResetRequest.objects.count() < 2 and demo_res:
            PasswordResetRequest.objects.get_or_create(
                ref_code='SU-PWD-DEMO01',
                defaults={
                    'identifier': demo_res.student.university_id,
                    'phone': demo_res.student.phone or '777123456',
                    'target_authority': 'ALL',
                    'note': 'طلب تجريبي لاستعادة كلمة المرور عبر شؤون الطلاب',
                    'target_user': demo_res.student.user,
                    'student': demo_res.student,
                    'resolved': False,
                },
            )

        # 9. Seed rich today's attendance sheet across active residents so /reports/?type=attendance looks great!
        if AttendanceRecord.objects.filter(date=today).count() < 30:
            for idx, res in enumerate(active_male_res[:18] + active_fem_res[:8]):
                st_val = (
                    AttendanceRecord.Status.ON_LEAVE if idx % 9 == 0
                    else (AttendanceRecord.Status.ABSENT if idx % 7 == 0 else AttendanceRecord.Status.PRESENT)
                )
                AttendanceRecord.objects.get_or_create(
                    residency=res,
                    date=today,
                    defaults={
                        'student': res.student,
                        'building': res.building,
                        'shift_name': 'التحضير المسائي الرسمي (10:00 م)',
                        'status': st_val,
                        'supervisor': sup_u,
                    },
                )

        self.stdout.write(self.style.SUCCESS('Defense-ready operational dataset seeded 100% successfully!'))
