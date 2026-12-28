"""
Management Command: `python manage.py seed_female_branch`
Seeds the complete Female Student Housing Branch (`فرع سكن الطالبات` — `BR-FEMALE`)
without touching the 1,000 Male Branch applicants:
  - Enforces strict UserRole scopes for `branch_male`, `branch_female`, `sup_b1`, and `sup_f1`
  - 2 Female Buildings (`مبنى الزهراء - طالبات`, `مبنى بلقيس - طالبات`): 80 double rooms = 160 beds
  - 76 Returning Female Residents (including active demo female resident `202620001` فاطمة عبدالرحمن الحميري
    with verified Mahram/Guardian + a pending leave awaiting guardian verification) + 4 Maintenance beds
    => 80 Net Vacant Seats for Female Freshmen!
  - 220 Female Freshmen Applicants ranked via Automated Merit Engine (80 Accepted, 40 Waitlisted, 80 Rejected, 20 Ineligible)
  - Advances 4 top accepted applicants through Medical Fit -> `SECURITY_PENDING` so Security Guard queue is populated too!
"""
import random
from decimal import Decimal
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User, UserRole
from apps.admissions.models import Document, HousingApplication
from apps.admissions.services import run_merit_batch_for_branch
from apps.clearances.models import MedicalExamination
from apps.clearances.services import record_medical_exam
from apps.governance.models import AdmissionPolicy, EligibilityPolicy, HousingBranch, HousingYear, HousingYearBranch
from apps.housing.models import Bed, BedAssignment, Building, Floor, HousingCard, Residence, Room
from apps.operations.models import LeaveRequest, LeaveType
from apps.saar.models import AcademicRecord, Guardian, Student


FEMALE_NAMES = [
    'فاطمة', 'عائشة', 'مريم', 'زينب', 'سارة', 'هدى', 'سمية', 'أروى', 'بلقيس', 'آية',
    'تسنيم', 'صفاء', 'وفاء', 'إيمان', 'أسماء', 'خديجة', 'رقية', 'سلمى', 'ندى', 'هاجر',
    'دعاء', 'شيماء', 'ماريا', 'حنان', 'بشرى', 'روان', 'عبير', 'سندس', 'أمل', 'منال',
]

MALE_FATHER_NAMES = [
    'عبدالرحمن', 'محمد', 'عبدالله', 'أحمد', 'علي', 'إبراهيم', 'خالد', 'صالح', 'حسين', 'يحيى',
    'يوسف', 'عمر', 'منصور', 'نبيل', 'طارق', 'ماجد', 'سامي', 'وليد', 'حمزة', 'رشاد',
]

FAMILY_NAMES = [
    'الحميري', 'الأهنومي', 'الشامي', 'المخلافي', 'الشرعبي', 'الزبيري', 'المقطري', 'العولقي',
    'الحضرمي', 'اليافعي', 'الإرياني', 'البعداني', 'الحبيشي', 'الكبسي', 'الجنداري', 'السماوي',
    'النعمان', 'الوزير', 'الكثيري', 'الذماري',
]

COLLEGES = [
    ('11', 'كلية الطب والعلوم الصحية', 'الطب البشري', 'الطب البشري'),
    ('12', 'كلية طب الأسنان', 'طب وجراحة الفم والأسنان', 'طب الأسنان'),
    ('13', 'كلية الصيدلة', 'الصيدلة السريرية', 'الصيدلة'),
    ('14', 'كلية الهندسة', 'الهندسة المعمارية', 'الهندسة المعمارية'),
    ('16', 'كلية الحاسوب وتكنولوجيا المعلومات', 'علوم الحاسوب', 'علوم الحاسوب'),
    ('17', 'كلية العلوم', 'الكيمياء الحيوية', 'الكيمياء'),
    ('18', 'كلية التجارة والاقتصاد', 'المحاسبة', 'المحاسبة'),
    ('20', 'كلية اللغات', 'اللغة الإنجليزية والترجمة', 'الترجمة'),
]

ELIGIBLE_GOVS = [
    'تعز', 'إب', 'حضرموت', 'عدن', 'الحديدة', 'ذمار', 'حجة', 'عمران',
    'المحويت', 'البيضاء', 'الضالع', 'لحج', 'شبوة', 'مأرب', 'ريمة',
]


class Command(BaseCommand):
    help = 'Seed Female Student Housing Branch (160 beds, 76 returning, 220 female applicants) and RBAC branch scopes.'

    def handle(self, *args, **options):
        rng = random.Random(202699)
        pw_student = make_password('Student#2026')
        pw_staff = make_password('Staff#2026')

        with transaction.atomic():
            br_male = HousingBranch.objects.get(code='BR-MALE')
            br_fem = HousingBranch.objects.get(code='BR-FEMALE')
            yr_prev = HousingYear.objects.get(name='2025/2026م')
            yr_cur = HousingYear.objects.get(name='2026/2027م')
            admin_user = User.objects.filter(username='admissions').first()
            doc_user = User.objects.filter(username='hospital_doc').first()

            # Ensure frozen Eligibility & Admission policies exist for Female Branch
            EligibilityPolicy.objects.update_or_create(
                academic_year=yr_cur,
                branch=br_fem,
                version=1,
                defaults={
                    'exclude_local_capital_residents': True,
                    'excluded_governorates_csv': 'أمانة العاصمة',
                    'min_gpa': Decimal('65.00'),
                    'require_regular_enrollment': True,
                    'allow_parallel_system': True,
                    'is_frozen': True,
                    'frozen_at': timezone.now(),
                },
            )
            AdmissionPolicy.objects.update_or_create(
                academic_year=yr_cur,
                branch=br_fem,
                version=1,
                defaults={
                    'weight_distance': 40,
                    'weight_gpa': 35,
                    'weight_college_priority': 15,
                    'weight_system': 10,
                    'prioritize_general_system': True,
                    'is_frozen': True,
                    'frozen_at': timezone.now(),
                },
            )

            # Create dedicated Female Building Supervisor `sup_f1`
            sup_f1, _ = User.objects.update_or_create(
                username='sup_f1',
                defaults={
                    'first_name': 'سمية',
                    'last_name': 'الكبسي',
                    'role': Role.Code.BUILDING_SUPERVISOR,
                    'job_title': 'مشرفة مبنى الزهراء - سكن الطالبات',
                    'phone_number': '777550011',
                    'password': pw_staff,
                    'is_active': True,
                },
            )

            # Clean old female branch records for idempotent re-seeding
            HousingApplication.objects.filter(branch=br_fem).delete()
            Residence.objects.filter(branch=br_fem).delete()
            Student.objects.filter(eligible_branch=br_fem).delete()
            User.objects.filter(role=Role.Code.STUDENT, username__startswith='26F').delete()
            User.objects.filter(role=Role.Code.STUDENT, username__startswith='24F').delete()
            User.objects.filter(username='202620001').delete()
            Building.objects.filter(branch=br_fem).delete()

            br_fem.capacity = 160
            br_fem.save(update_fields=['capacity'])
            HousingYearBranch.objects.update_or_create(
                academic_year=yr_cur,
                branch=br_fem,
                defaults={'total_capacity': 160, 'freshmen_capacity': 80, 'renewal_capacity': 76},
            )

            # Build 2 Female Buildings: مبنى الزهراء (FA) & مبنى بلقيس (FB) — 40 double rooms each = 80 rooms & 160 beds
            fem_beds = []
            fem_buildings = {}
            for code_tag, b_name in [('FA', 'مبنى الزهراء - طالبات'), ('FB', 'مبنى بلقيس - طالبات')]:
                bldg = Building.objects.create(
                    branch=br_fem,
                    code=f'BLD-{code_tag}',
                    name=b_name,
                    floors_count=3,
                    supervisor=sup_f1,
                    notes='مبنى مخصص للطالبات بمعايير خصوصية وحراسة نسائية (40 غرفة مزدوجة = 80 سريراً)',
                )
                fem_buildings[code_tag] = bldg
                fls = {fn: Floor.objects.create(building=bldg, floor_number=fn, name=f'الطابق {fn}') for fn in (1, 2, 3)}
                rooms_batch = []
                for fn, cnt in [(1, 13), (2, 13), (3, 14)]:
                    for r_i in range(1, cnt + 1):
                        rooms_batch.append(Room(
                            building=bldg,
                            floor=fls[fn],
                            room_number=f'{code_tag}{fn}{r_i:02d}',
                            capacity=2,
                            max_hosting_extra_capacity=1,
                            notes='غرفة مزدوجة — سكن الطالبات',
                        ))
                Room.objects.bulk_create(rooms_batch)
                created_rms = list(Room.objects.filter(building=bldg).order_by('id'))
                beds_batch = []
                for rm in created_rms:
                    beds_batch.append(Bed(room=rm, bed_number='B1', status=Bed.Status.AVAILABLE))
                    beds_batch.append(Bed(room=rm, bed_number='B2', status=Bed.Status.AVAILABLE))
                Bed.objects.bulk_create(beds_batch)
                b_beds = list(Bed.objects.filter(room__building=bldg).select_related('room__building').order_by('id'))
                # 2 maintenance beds per building = 4 maintenance beds total
                Bed.objects.filter(id__in=[b.id for b in b_beds[-2:]]).update(status=Bed.Status.MAINTENANCE)
                fem_beds.extend(b_beds[:-2])

            # Scope RBAC UserRole assignments strictly so Male & Female staff are 100% isolated!
            role_bm = Role.objects.filter(code=Role.Code.BRANCH_MANAGER).first()
            role_sup = Role.objects.filter(code=Role.Code.BUILDING_SUPERVISOR).first()
            bld_male_a = Building.objects.filter(branch=br_male).order_by('id').first()

            for uname, r_obj, sc_type, sc_br, sc_bld in [
                ('branch_male', role_bm, UserRole.ScopeType.BRANCH, br_male, None),
                ('branch_female', role_bm, UserRole.ScopeType.BRANCH, br_fem, None),
                ('sup_b1', role_sup, UserRole.ScopeType.BUILDING, br_male, bld_male_a),
                ('sup_f1', role_sup, UserRole.ScopeType.BUILDING, br_fem, fem_buildings['FA']),
            ]:
                u_obj = User.objects.filter(username=uname).first()
                if u_obj and r_obj:
                    UserRole.objects.filter(user=u_obj).delete()
                    UserRole.objects.create(
                        user=u_obj,
                        role=r_obj,
                        scope_type=sc_type,
                        branch=sc_br,
                        building=sc_bld,
                        is_primary=True,
                        is_active=True,
                    )

            # 1. Create Demo Active Female Resident `202620001` (فاطمة عبدالرحمن الحميري) in Bed #0 + 75 Returning Female Residents (= 76 occupied)
            occupied_fem_beds = fem_beds[:76]
            u_fatima = User.objects.create(
                username='202620001',
                password=pw_student,
                first_name='فاطمة',
                last_name='الحميري',
                role=Role.Code.STUDENT,
                phone_number='777889900',
                is_active=True,
            )
            st_fatima = Student.objects.create(
                user=u_fatima,
                university_id='202620001',
                national_id='01029900011',
                full_name='فاطمة عبدالرحمن محمد الحميري',
                gender=Student.Gender.FEMALE,
                blood_type='A+',
                phone='777889900',
                governorate='تعز',
                permanent_address='تعز — القاهرة',
                eligible_branch=br_fem,
            )
            Guardian.objects.create(
                student=st_fatima,
                role_type=Guardian.RoleType.GUARDIAN,
                full_name='عبدالرحمن محمد الحميري',
                relationship='أب',
                national_id='01015544332',
                phone='777123456',
                is_verified=True,
            )
            Guardian.objects.create(
                student=st_fatima,
                role_type=Guardian.RoleType.PROXY,
                full_name='أسامة عبدالرحمن الحميري',
                relationship='أخ (محرم مفوض للاستلام)',
                national_id='01018877665',
                phone='777654321',
                is_verified=True,
            )
            AcademicRecord.objects.create(
                student=st_fatima,
                academic_year=yr_cur,
                college='كلية الطب والعلوم الصحية',
                department='الطب البشري',
                major='الطب البشري',
                level='المستوى الثالث',
                study_system='GENERAL',
                gpa=Decimal('94.50'),
                enrollment_status='مقيدة منتظمة',
                transcript_status='ناجحة ومنقولة',
                saar_reference='SAAR-F-202620001',
            )
            b_f0 = occupied_fem_beds[0]
            b_f0.status = Bed.Status.OCCUPIED
            b_f0.save(update_fields=['status'])
            res_fatima = Residence.objects.create(
                academic_year=yr_cur,
                student=st_fatima,
                branch=br_fem,
                building=b_f0.room.building,
                room=b_f0.room,
                bed=b_f0,
                status=Residence.Status.ACTIVE,
                key_received=True,
                activated_at=timezone.now(),
            )
            BedAssignment.objects.create(residency=res_fatima, building=b_f0.room.building, room=b_f0.room, bed=b_f0, is_current=True)
            HousingCard.objects.create(
                residency=res_fatima,
                card_number='CARD-F-2026-0001',
                student_barcode='202620001',
                status=HousingCard.Status.ACTIVE,
            )
            lt_obj = LeaveType.objects.first()
            LeaveRequest.objects.create(
                residency=res_fatima,
                student=st_fatima,
                branch=br_fem,
                leave_type_ref=lt_obj,
                leave_type='إجازة نهاية أسبوع / زيارة عائلية',
                start_date=timezone.localdate(),
                end_date=timezone.localdate() + timezone.timedelta(days=3),
                destination='محافظة تعز — منزل الأسرة',
                emergency_contact_phone='777123456',
                reason='سفر لزيارة الأسرة | المحرم المرافق: عبدالرحمن محمد الحميري (أب)',
                guardian_verified=False,
                status=LeaveRequest.Status.PENDING,
            )

            # Bulk-create 75 additional Returning Female Residents (occupying beds 1..75)
            ret_f_users = []
            for i in range(1, 76):
                uid = f'24F1{i:04d}'
                fn = rng.choice(FEMALE_NAMES)
                ln = rng.choice(FAMILY_NAMES)
                ret_f_users.append(User(
                    username=uid,
                    password=pw_student,
                    first_name=fn,
                    last_name=ln,
                    role=Role.Code.STUDENT,
                    phone_number=f'77{rng.randint(1000000, 9999999)}',
                    is_active=True,
                ))
            User.objects.bulk_create(ret_f_users)
            ret_f_users_db = list(User.objects.filter(username__startswith='24F1').order_by('id'))

            ret_f_students = []
            for idx, u in enumerate(ret_f_users_db, start=1):
                f2 = rng.choice(MALE_FATHER_NAMES)
                f3 = rng.choice(MALE_FATHER_NAMES)
                gov = rng.choice(ELIGIBLE_GOVS)
                ret_f_students.append(Student(
                    user=u,
                    university_id=u.username,
                    national_id=f'0224{idx:07d}',
                    full_name=f'{u.first_name} {f2} {f3} {u.last_name}',
                    gender=Student.Gender.FEMALE,
                    phone=u.phone_number,
                    governorate=gov,
                    permanent_address=f'{gov} — المركز',
                    eligible_branch=br_fem,
                ))
            Student.objects.bulk_create(ret_f_students)
            ret_f_students_db = list(Student.objects.filter(user__in=ret_f_users_db).order_by('id'))

            f_acads, f_res_cur, f_res_prev, f_guards, f_bed_ids = [], [], [], [], []
            for idx, st in enumerate(ret_f_students_db, start=1):
                _, col_n, dept, maj = COLLEGES[idx % len(COLLEGES)]
                f_acads.append(AcademicRecord(
                    student=st,
                    academic_year=yr_cur,
                    college=col_n,
                    department=dept,
                    major=maj,
                    level=rng.choice(['المستوى الثاني', 'المستوى الثالث', 'المستوى الرابع']),
                    study_system='GENERAL',
                    gpa=Decimal(str(round(rng.uniform(76.0, 97.0), 2))),
                    enrollment_status='مقيدة منتظمة',
                ))
                f_guards.append(Guardian(
                    student=st,
                    role_type=Guardian.RoleType.GUARDIAN,
                    full_name=f'ولي أمر {st.full_name}',
                    relationship='أب',
                    phone=f'77{rng.randint(1000000, 9999999)}',
                ))
                b_obj = occupied_fem_beds[idx]
                f_bed_ids.append(b_obj.id)
                f_res_prev.append(Residence(
                    academic_year=yr_prev, student=st, branch=br_fem,
                    building=b_obj.room.building, room=b_obj.room, bed=b_obj,
                    status=Residence.Status.HISTORICAL, key_received=True,
                ))
                f_res_cur.append(Residence(
                    academic_year=yr_cur, student=st, branch=br_fem,
                    building=b_obj.room.building, room=b_obj.room, bed=b_obj,
                    status=Residence.Status.ACTIVE, key_received=True, activated_at=timezone.now(),
                ))
            Bed.objects.filter(id__in=f_bed_ids).update(status=Bed.Status.OCCUPIED)
            AcademicRecord.objects.bulk_create(f_acads)
            Guardian.objects.bulk_create(f_guards)
            Residence.objects.bulk_create(f_res_prev)
            Residence.objects.bulk_create(f_res_cur)

            vac_fem = Bed.objects.filter(room__building__branch=br_fem, status=Bed.Status.AVAILABLE).count()
            assert vac_fem == 80, f'Expected 80 vacant female beds, got {vac_fem}'

            # 2. Bulk-create 220 Female Freshmen Applicants competing for the 80 Female Branch seats!
            ff_users, ff_specs = [], []
            for i in range(1, 221):
                col_code, col_n, dept, maj = COLLEGES[i % len(COLLEGES)]
                sys_code = 'GENERAL' if rng.random() < 0.85 else 'PARALLEL'
                uid = f'26F{col_code}{i:03d}'
                fn = rng.choice(FEMALE_NAMES)
                f2 = rng.choice(MALE_FATHER_NAMES)
                f3 = rng.choice(MALE_FATHER_NAMES)
                ln = rng.choice(FAMILY_NAMES)
                full = f'{fn} {f2} {f3} {ln}'
                if i <= 12:
                    gov, gpa, enr = 'أمانة العاصمة', round(rng.uniform(78.0, 94.0), 2), 'مقيد منتظم'
                elif i <= 20:
                    gov, gpa, enr = rng.choice(ELIGIBLE_GOVS), round(rng.uniform(58.0, 64.2), 2), 'مقيد منتظم'
                else:
                    gov, gpa, enr = rng.choice(ELIGIBLE_GOVS), round(rng.uniform(70.0, 99.4), 2), 'مقيد منتظم'
                ff_users.append(User(
                    username=uid, password=pw_student, first_name=fn, last_name=ln,
                    role=Role.Code.STUDENT, phone_number=f'77{rng.randint(1000000, 9999999)}', is_active=True,
                ))
                ff_specs.append((uid, full, col_n, dept, maj, sys_code, gov, gpa, enr))

            User.objects.bulk_create(ff_users)
            ff_umap = {u.username: u for u in User.objects.filter(username__in=[x[0] for x in ff_specs])}
            ff_students = [
                Student(
                    user=ff_umap[uid], university_id=uid, national_id=f'0226{idx:07d}',
                    full_name=full, gender=Student.Gender.FEMALE, phone=ff_umap[uid].phone_number,
                    governorate=gov, permanent_address=f'{gov} — المديرية', eligible_branch=br_fem,
                )
                for idx, (uid, full, col_n, dept, maj, sys_code, gov, gpa, enr) in enumerate(ff_specs, start=1)
            ]
            Student.objects.bulk_create(ff_students)
            ff_smap = {s.university_id: s for s in Student.objects.filter(university_id__in=[x[0] for x in ff_specs])}

            ff_acads = [
                AcademicRecord(
                    student=ff_smap[uid], academic_year=yr_cur, college=col_n, department=dept,
                    major=maj, level='المستوى الأول', study_system=sys_code, gpa=Decimal(str(gpa)),
                    enrollment_status=enr, saar_reference=f'SAAR-26F-{uid}', is_verified_from_saar=True,
                )
                for uid, full, col_n, dept, maj, sys_code, gov, gpa, enr in ff_specs
            ]
            AcademicRecord.objects.bulk_create(ff_acads)
            ff_amap = {a.student_id: a for a in AcademicRecord.objects.filter(student__in=ff_smap.values())}

            ff_apps, ff_guards = [], []
            for idx, (uid, full, col_n, dept, maj, sys_code, gov, gpa, enr) in enumerate(ff_specs, start=1):
                st = ff_smap[uid]
                ff_guards.append(Guardian(
                    student=st, role_type=Guardian.RoleType.GUARDIAN,
                    full_name=f'ولي أمر {st.full_name}', relationship='أب',
                    phone=f'77{rng.randint(1000000, 9999999)}', is_verified=True,
                ))
                ff_apps.append(HousingApplication(
                    application_number=f'SU-2026-F{idx:04d}',
                    application_type=HousingApplication.AppType.FRESHMAN,
                    submission_channel=HousingApplication.Channel.PORTAL,
                    academic_year=yr_cur,
                    branch=br_fem,
                    student=st,
                    academic_snapshot=ff_amap[st.id],
                    status=HousingApplication.Status.DOCS_VERIFIED,
                    submitted_by=st.user,
                ))
            Guardian.objects.bulk_create(ff_guards)
            HousingApplication.objects.bulk_create(ff_apps)

            created_f_apps = list(HousingApplication.objects.filter(application_number__startswith='SU-2026-F').only('id'))
            f_docs = []
            for a in created_f_apps:
                f_docs.append(Document(application_id=a.id, doc_type='ID_FRONT', title='البطاقة الشخصية — أمام', status=Document.Status.APPROVED))
                f_docs.append(Document(application_id=a.id, doc_type='ID_BACK', title='البطاقة الشخصية — خلف', status=Document.Status.APPROVED))
                f_docs.append(Document(application_id=a.id, doc_type='ID_SELFIE', title='صورة مطابقة الهوية', status=Document.Status.APPROVED))
            Document.objects.bulk_create(f_docs, batch_size=500)

            # Run Automated Merit Ranking on Female Branch (220 applicants -> 80 seats, 40 waitlist)!
            f_batch = run_merit_batch_for_branch(br_fem, seats_limit=80, waitlist_quota=40, actor=admin_user)

            # Also record Medical Fit on 3 accepted male + 2 accepted female applicants so Security Portal has 5 ready candidates!
            sample_med_apps = list(
                HousingApplication.objects.filter(branch=br_male, status=HousingApplication.Status.MERIT_APPROVED).order_by('-merit_score')[10:13]
            ) + list(
                HousingApplication.objects.filter(branch=br_fem, status=HousingApplication.Status.MERIT_APPROVED).order_by('-merit_score')[5:7]
            )
            for m_app in sample_med_apps:
                record_medical_exam(m_app, status=MedicalExamination.Status.FIT, hospital_name='مستشفى الكويت الجامعي', actor=doc_user)

        self.stdout.write(self.style.SUCCESS(
            f'FEMALE BRANCH SEEDED! 2 Buildings (FA, FB) = 80 Rooms = 160 Beds | '
            f'76 Returning Occupied + 4 Maintenance = 80 Vacant | '
            f'Ranked {f_batch.total_candidates} Female Freshmen in {f_batch.execution_ms}ms -> '
            f'Accepted: {f_batch.accepted_count} (Cut-off: {f_batch.cutoff_score}) | '
            f'Waitlist: {f_batch.waitlisted_count} | Rejected: {f_batch.rejected_count} | Ineligible: {f_batch.ineligible_count}'
        ))
