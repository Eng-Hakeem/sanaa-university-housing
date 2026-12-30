"""
Comprehensive Automated Unit & Integration Test Suite for Sana'a University Housing Platform.
Run via: `py backend/manage.py test`
"""
from datetime import timedelta
from decimal import Decimal
from io import BytesIO
import openpyxl

from django.test import Client, TestCase
from django.utils import timezone

from apps.accounts.models import Role, User, UserRole
from apps.admissions.models import Document, HousingApplication
from apps.admissions.services import (
    close_freshmen_period_for_branch,
    exclude_or_replace_accepted_student,
    manual_accept_application,
    manual_reject_application,
    register_student_via_saar,
    run_merit_batch_for_branch,
)
from apps.core.models import AuditLog
from apps.governance.models import (
    AdmissionPolicy,
    ApplicationPeriod,
    EligibilityPolicy,
    GovernorateScoringRule,
    HousingBranch,
    HousingYear,
)
from apps.housing.models import Bed, Building, Floor, Residence, Room
from apps.housing.services import allocate_bed_atomic
from apps.operations.models import LeaveRequest
from apps.operations.services import approve_leave_request, handle_student_portal_post
from apps.saar.models import AcademicRecord, Student


class HousingPlatformDefenseTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        self.year = HousingYear.objects.create(
            name='2026/2027م',
            status=HousingYear.Status.OPEN,
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=300),
            freshmen_portal_open=True,
        )
        self.male_branch = HousingBranch.objects.create(
            code='BR-MALE',
            name='فرع سكن الطلاب',
            branch_type=HousingBranch.BranchType.MALE,
            capacity=10,
        )
        self.female_branch = HousingBranch.objects.create(
            code='BR-FEMALE',
            name='فرع سكن الطالبات',
            branch_type=HousingBranch.BranchType.FEMALE,
            capacity=10,
        )
        self.bldg_m = Building.objects.create(branch=self.male_branch, code='BLD-A', name='مبنى A', floors_count=1)
        self.floor_m = Floor.objects.create(building=self.bldg_m, floor_number=1, name='الطابق 1')
        self.room_m = Room.objects.create(building=self.bldg_m, floor=self.floor_m, room_number='A101', capacity=4)
        self.beds_m = [
            Bed.objects.create(room=self.room_m, bed_number=f'B{i}', status=Bed.Status.AVAILABLE)
            for i in range(1, 5)
        ]

        self.bldg_f = Building.objects.create(branch=self.female_branch, code='BLD-F1', name='مبنى الزهراء', floors_count=1)
        self.floor_f = Floor.objects.create(building=self.bldg_f, floor_number=1, name='الطابق 1')
        self.room_f = Room.objects.create(building=self.bldg_f, floor=self.floor_f, room_number='Z101', capacity=2)
        self.bed_f1 = Bed.objects.create(room=self.room_f, bed_number='B1', status=Bed.Status.AVAILABLE)

        for br in (self.male_branch, self.female_branch):
            EligibilityPolicy.objects.create(
                academic_year=self.year,
                branch=br,
                is_frozen=True,
                min_gpa=Decimal('65.00'),
                exclude_local_capital_residents=True,
                excluded_governorates_csv='أمانة العاصمة',
            )
            AdmissionPolicy.objects.create(
                academic_year=self.year,
                branch=br,
                is_frozen=True,
                weight_distance=40,
                weight_gpa=35,
                weight_college_priority=15,
                weight_system=10,
            )
            ApplicationPeriod.objects.create(
                academic_year=self.year,
                branch=br,
                title=f'تقديم المستجدين — {br.name}',
                target_audience=ApplicationPeriod.Audience.FRESHMEN,
                start_date=today - timedelta(days=10),
                end_date=today + timedelta(days=10),
                status=ApplicationPeriod.Status.ACTIVE,
            )

        self.director = User.objects.create_user(
            username='test_director',
            password='Staff#2026',
            role=Role.Code.HOUSING_DIRECTOR,
            is_staff=True,
        )
        self.male_mgr = User.objects.create_user(
            username='test_branch_male',
            password='Staff#2026',
            role=Role.Code.BRANCH_MANAGER,
            is_staff=True,
        )
        bm_role = Role.objects.filter(code=Role.Code.BRANCH_MANAGER).first()
        if bm_role:
            UserRole.objects.create(
                user=self.male_mgr,
                role=bm_role,
                scope_type=UserRole.ScopeType.BRANCH,
                branch=self.male_branch,
                is_primary=True,
            )

    def _make_applicant(self, uid: str, name: str, gov: str, gpa: float = 90.0, local_rel: bool = False, submitted_offset_hours: int = 0):
        u = User.objects.create_user(username=uid, password='Student#2026', role=Role.Code.STUDENT)
        st = Student.objects.create(
            user=u,
            university_id=uid,
            full_name=name,
            gender=Student.Gender.MALE,
            governorate=gov,
            has_local_first_degree_relative=local_rel,
            local_relative_details='والد مقيم في صنعاء' if local_rel else '',
            eligible_branch=self.male_branch,
        )
        acad = AcademicRecord.objects.create(
            student=st,
            academic_year=self.year,
            college='كلية الطب والعلوم الصحية',
            major='طب عام',
            study_system='GENERAL',
            gpa=Decimal(str(gpa)),
            enrollment_status='مقيد منتظم',
        )
        app = HousingApplication.objects.create(
            application_number=f'SU-TEST-{uid}',
            application_type=HousingApplication.AppType.FRESHMAN,
            academic_year=self.year,
            branch=self.male_branch,
            student=st,
            academic_snapshot=acad,
            status=HousingApplication.Status.DOCS_VERIFIED,
            submitted_by=u,
        )
        Document.objects.create(application=app, doc_type='ID_FRONT', title='البطاقة الأمامية', status=Document.Status.APPROVED)
        target_dt = timezone.now() - timedelta(days=5) + timedelta(hours=submitted_offset_hours)
        HousingApplication.objects.filter(id=app.id).update(submitted_at=target_dt)
        app.refresh_from_db()
        return app

    def test_01_bootstrap_roles_and_governorate_rules_exist(self):
        self.assertGreaterEqual(Role.objects.count(), 12)
        self.assertGreaterEqual(GovernorateScoringRule.objects.count(), 20)

    def test_02_saar_lookup_api_contract(self):
        c = Client()
        r_ok = c.get('/admissions/api/saar-lookup/?university_id=26110012').json()
        self.assertTrue(r_ok['ok'])
        self.assertTrue(r_ok['found'])
        self.assertEqual(r_ok['data']['university_id'], '26110012')

        r_bad = c.get('/admissions/api/saar-lookup/?university_id=99999999').json()
        self.assertFalse(r_bad['ok'])

    def test_03_auto_rejection_for_capital_and_first_degree_local_relative(self):
        ok, app_no, _ = register_student_via_saar(
            '26110012',
            'Student#2026',
            {'governorate': 'تعز', 'phone': '777111222', 'address': 'تعز', 'has_local_first_degree_relative': '1', 'local_relative_details': 'أب مقيم في صنعاء'},
            {},
        )
        self.assertTrue(ok)
        app = HousingApplication.objects.get(application_number=app_no)
        self.assertEqual(app.status, HousingApplication.Status.INELIGIBLE)
        self.assertIn('قريب من الدرجة الأولى', app.rejection_reason)

    def test_04_proportional_geographic_distance_scoring(self):
        GovernorateScoringRule.sync_distance_percentages()
        app_far = self._make_applicant('269001', 'طالب سقطرى', 'سقطرى', gpa=85.0)
        app_mid = self._make_applicant('269002', 'طالب حضرموت', 'حضرموت', gpa=85.0)
        app_near = self._make_applicant('269003', 'طالب ذمار', 'ذمار', gpa=85.0)

        close_freshmen_period_for_branch(self.year, self.male_branch, actor=self.director)
        run_merit_batch_for_branch(self.year and self.male_branch, seats_limit=3, actor=self.director)

        app_far.refresh_from_db()
        app_mid.refresh_from_db()
        app_near.refresh_from_db()
        self.assertEqual(float(app_far.score_distance), 40.0)
        self.assertGreater(float(app_far.score_distance), float(app_mid.score_distance))
        self.assertGreater(float(app_mid.score_distance), float(app_near.score_distance))

    def test_05_merit_blocked_while_application_period_is_open(self):
        self._make_applicant('269010', 'طالب مؤهل', 'تعز', gpa=90.0)
        with self.assertRaises(ValueError):
            run_merit_batch_for_branch(self.male_branch, seats_limit=1, actor=self.director)

    def test_06_first_submitted_tie_breaker_and_one_time_merit_lock(self):
        # Two identical applicants (same governorate, college, GPA, system) competing for 1 seat!
        early_app = self._make_applicant('269021', 'المتقدم الأسبق', 'عدن', gpa=91.0, submitted_offset_hours=1)
        late_app = self._make_applicant('269022', 'المتقدم المتأخر', 'عدن', gpa=91.0, submitted_offset_hours=8)
        cap_inelig = self._make_applicant('269023', 'متقدم العاصمة', 'أمانة العاصمة', gpa=99.0)

        close_freshmen_period_for_branch(self.year, self.male_branch, actor=self.director)
        batch = run_merit_batch_for_branch(self.male_branch, seats_limit=1, actor=self.director)

        early_app.refresh_from_db()
        late_app.refresh_from_db()
        cap_inelig.refresh_from_db()

        self.assertEqual(batch.total_candidates, 2)  # Only 2 eligible competed; capital resident excluded!
        self.assertEqual(early_app.merit_score, late_app.merit_score)
        self.assertEqual(early_app.status, HousingApplication.Status.MERIT_APPROVED)
        self.assertEqual(late_app.status, HousingApplication.Status.REJECTED)
        self.assertIn('تساوت نتيجتك', late_app.rejection_reason)
        self.assertEqual(cap_inelig.status, HousingApplication.Status.INELIGIBLE)

        # Second merit execution MUST be strictly blocked
        with self.assertRaises(ValueError):
            run_merit_batch_for_branch(self.male_branch, seats_limit=1, actor=self.director)

    def test_07_hybrid_manual_committee_decisions_preserved_and_subtracted(self):
        manual_acc = self._make_applicant('269031', 'مقبول يدوياً', 'تعز', gpa=80.0)
        manual_rej = self._make_applicant('269032', 'مرفوض يدوياً', 'حضرموت', gpa=98.0)
        auto_cand1 = self._make_applicant('269033', 'مؤهل مفاضلة 1', 'سقطرى', gpa=95.0)
        auto_cand2 = self._make_applicant('269034', 'مؤهل مفاضلة 2', 'ذمار', gpa=75.0)

        # Total beds in self.male_branch = 4. Manual accept 1 -> 3 remaining seats; manual reject 1.
        ok1, _ = manual_accept_application(manual_acc, note='أولوية خاصة', actor=self.director)
        ok2, _ = manual_reject_application(manual_rej, reason='مخالفة بيانات', actor=self.director)
        self.assertTrue(ok1 and ok2)

        close_freshmen_period_for_branch(self.year, self.male_branch, actor=self.director)
        batch = run_merit_batch_for_branch(self.male_branch, actor=self.director)
        self.assertEqual(batch.available_freshmen_seats, 3)  # 4 total beds - 1 manual accept = 3!
        self.assertEqual(batch.total_candidates, 2)  # Only the 2 undecided candidates entered merit!

        manual_acc.refresh_from_db()
        manual_rej.refresh_from_db()
        auto_cand1.refresh_from_db()
        self.assertEqual(manual_acc.status, HousingApplication.Status.MERIT_APPROVED)
        self.assertEqual(manual_rej.status, HousingApplication.Status.REJECTED)
        self.assertEqual(auto_cand1.status, HousingApplication.Status.MERIT_APPROVED)

    def test_08_post_acceptance_exclusion_and_committee_bed_replacement(self):
        res_app = self._make_applicant('269041', 'مقيم كثير الغياب', 'تعز', gpa=90.0)
        res_app.status = HousingApplication.Status.FINAL_APPROVED
        res_app.save(update_fields=['status'])
        ok_alloc, _ = allocate_bed_atomic(res_app, self.beds_m[0], actor=self.director)
        self.assertTrue(ok_alloc)

        rep_app = self._make_applicant('269042', 'البديل المختار', 'إب', gpa=88.0)
        rep_app.status = HousingApplication.Status.REJECTED
        rep_app.save(update_fields=['status'])

        ok_rep, _ = exclude_or_replace_accepted_student(
            target_student=res_app.student,
            reason_category='PROLONGED_ABSENCE',
            reason_notes='غياب طويل',
            replacement_app_id=rep_app.id,
            assign_freed_bed_directly=True,
            actor=self.director,
        )
        self.assertTrue(ok_rep)
        self.assertTrue(Residence.objects.filter(student=rep_app.student, bed=self.beds_m[0]).exists())
        self.assertTrue(Residence.objects.filter(student=res_app.student, status=Residence.Status.CLOSED).exists())

    def test_09_appeals_restricted_to_rejected_students(self):
        acc_app = self._make_applicant('269051', 'طالب مقبول', 'تعز', gpa=92.0)
        acc_app.status = HousingApplication.Status.MERIT_APPROVED
        acc_app.save(update_fields=['status'])
        ok_acc, _ = handle_student_portal_post(acc_app.student.user, 'submit_appeal', {'statement': 'اختبار'})
        self.assertFalse(ok_acc)

        rej_app = self._make_applicant('269052', 'طالب مرفوض', 'تعز', gpa=70.0)
        rej_app.status = HousingApplication.Status.REJECTED
        rej_app.save(update_fields=['status'])
        ok_rej, _ = handle_student_portal_post(rej_app.student.user, 'submit_appeal', {'statement': 'تظلم مسبب'})
        self.assertTrue(ok_rej)

    def test_10_female_branch_isolation_and_mahram_leave_guard(self):
        fem_u = User.objects.create_user(username='269061', password='Student#2026', role=Role.Code.STUDENT)
        fem_st = Student.objects.create(
            user=fem_u,
            university_id='269061',
            full_name='طالبة فرع الطالبات',
            gender=Student.Gender.FEMALE,
            governorate='عدن',
            eligible_branch=self.female_branch,
        )
        fem_res = Residence.objects.create(
            academic_year=self.year,
            student=fem_st,
            branch=self.female_branch,
            building=self.bldg_f,
            room=self.room_f,
            bed=self.bed_f1,
            status=Residence.Status.ACTIVE,
        )
        lv = LeaveRequest.objects.create(
            residency=fem_res,
            student=fem_st,
            branch=self.female_branch,
            leave_type='إجازة عائلية',
            start_date=timezone.localdate(),
            end_date=timezone.localdate() + timedelta(days=2),
            destination='عدن',
            reason='زيارة الأسرة',
        )
        # Approving female leave WITHOUT guardian verification MUST fail
        ok_no_guard, _ = approve_leave_request(lv, guardian_verified=False, actor=self.director)
        self.assertFalse(ok_no_guard)
        ok_with_guard, _ = approve_leave_request(lv, guardian_verified=True, note='تم التحقق من الأب', actor=self.director)
        self.assertTrue(ok_with_guard)

        # Male Branch Manager attempting to view Female Student Profile gets redirected
        c = Client()
        c.force_login(self.male_mgr)
        resp = c.get(f'/students/{fem_st.id}/')
        self.assertEqual(resp.status_code, 302)

    def test_11_rbac_direct_url_guard_403_and_audit_log(self):
        stu_app = self._make_applicant('269071', 'طالب اختبار الأمان', 'تعز')
        c = Client()
        c.force_login(stu_app.student.user)
        for restricted_url in ('/governance/policies/', '/reports/', '/accounts/users/', '/admissions/merit-ranking/'):
            resp = c.get(restricted_url)
            self.assertEqual(resp.status_code, 403, f'Expected 403 for student on {restricted_url}')

        self.assertTrue(AuditLog.objects.filter(action__contains='403').exists())

    def test_12_excel_report_export_and_import_template_download(self):
        it_user = User.objects.create_user(username='test_it', password='Staff#2026', role=Role.Code.IT_UNIT, is_staff=True)
        c = Client()
        c.force_login(self.director)
        rep_resp = c.get('/reports/?type=admissions&export=xlsx')
        self.assertEqual(rep_resp.status_code, 200)
        wb = openpyxl.load_workbook(BytesIO(rep_resp.content))
        self.assertEqual(wb.active.title, 'admissions')

        c.force_login(it_user)
        tpl_resp = c.get('/governance/data-import/?download_template=students')
        self.assertEqual(tpl_resp.status_code, 200)
        wb2 = openpyxl.load_workbook(BytesIO(tpl_resp.content))
        self.assertEqual(wb2.active.title, 'students')
