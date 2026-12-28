"""
Management Command: `python manage.py seed_merit_1000`
Builds the exact real-world Sana'a University Male Student Housing structure:
  - 4 Buildings (A, B, C, D), 3 Floors each:
      * 74 regular 2-bed rooms per building (148 beds)
      * 4 large K-rooms per building (4 beds each = 16 beds, max_hosting_extra_capacity=1 -> 4-5 capacity)
      => 78 rooms & 164 beds per building => 312 rooms & 656 total physical beds!
  - 324 Returning Residents from previous years occupying 324 beds + 12 Maintenance beds
      => Leaves EXACTLY 320 net vacant beds for Freshmen Merit Competition!
  - 1,000 Freshmen Applicants across all colleges & Yemeni governorates (including eligibility edge cases)
  - Executes the Automated Merit & Notification Engine (< 1.5s) producing:
      * 320 Provisionally Accepted
      * 150 Waitlisted with rank & reason
      * ~420 Rejected due to capacity/cutoff with exact score breakdown & notification
      * ~110 Ineligible (Capital residents / GPA < 65% / irregular SAAR enrollment) with exact reason & notification
"""
import random
from decimal import Decimal
from django.contrib.auth.hashers import make_password
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.admissions.models import Document, HousingApplication
from apps.admissions.services import run_merit_batch_for_branch
from apps.governance.models import HousingBranch, HousingYear, HousingYearBranch
from apps.housing.models import Bed, BedAssignment, Building, Floor, HousingCard, Residence, Room
from apps.saar.models import AcademicRecord, Guardian, Student


FIRST_NAMES = [
    'أحمد', 'محمد', 'عبدالله', 'علي', 'إبراهيم', 'يوسف', 'خالد', 'عمر', 'سيف', 'حكيم',
    'أسامة', 'طارق', 'ياسر', 'ماجد', 'نبيل', 'صادق', 'سامي', 'وليد', 'عمار', 'حمزة',
    'بلال', 'معاذ', 'أنس', 'زياد', 'بسام', 'فؤاد', 'عصام', 'منصور', 'صلاح', 'جمال',
    'عبدالرحمن', 'عبدالملك', 'عبدالعزيز', 'عبدالكريم', 'سلطان', 'مراد', 'معين', 'نصر', 'رشاد', 'هشام',
]

FAMILY_NAMES = [
    'الحميري', 'الأهنومي', 'الخزان', 'الغيلي', 'صوفان', 'الشامي', 'المخلافي', 'الشرعبي', 'القوسي', 'الزبيري',
    'المقطري', 'العولقي', 'الحضرمي', 'اليافعي', 'الضالعي', 'البيحاني', 'المأربي', 'الصعدي', 'الحجوري', 'الذماري',
    'الإرياني', 'العواضي', 'البعداني', 'الحبيشي', 'الوصابي', 'الريمي', 'الكثيري', 'المنهالي', 'بامخرمة', 'باعوم',
    'النعمان', 'الزنداني', 'الحمدي', 'الثور', 'المتوكل', 'الوزير', 'الكبسي', 'الجنداري', 'السماوي', 'الهمداني',
]

COLLEGES = [
    ('11', 'كلية الطب والعلوم الصحية', 'الطب البشري', 'الطب البشري'),
    ('12', 'كلية طب الأسنان', 'طب وجراحة الفم والأسنان', 'طب الأسنان'),
    ('13', 'كلية الصيدلة', 'الصيدلة السريرية', 'الصيدلة'),
    ('14', 'كلية الهندسة', 'الهندسة المدنية والكهربائية', 'الهندسة'),
    ('16', 'كلية الحاسوب وتكنولوجيا المعلومات', 'علوم الحاسوب', 'علوم الحاسوب'),
    ('17', 'كلية العلوم', 'الفيزياء والكيمياء', 'العلوم التطبيقية'),
    ('21', 'كلية البترول والموارد الطبيعية', 'هندسة النفط والغاز', 'هندسة النفط'),
    ('22', 'كلية الزراعة والأغذية والبيئة', 'الإنتاج النباتي', 'العلوم الزراعية'),
    ('18', 'كلية التجارة والاقتصاد', 'المحاسبة وإدارة الأعمال', 'المحاسبة'),
    ('19', 'كلية الشريعة والقانون', 'القانون العام', 'الشريعة والقانون'),
    ('20', 'كلية اللغات', 'الترجمة واللغة الإنجليزية', 'الترجمة'),
    ('23', 'كلية الإعلام', 'الصحافة والإعلام الرقمي', 'الإعلام'),
]

ELIGIBLE_GOVERNORATES = [
    'حضرموت', 'المهرة', 'سقطرى', 'عدن', 'شبوة', 'أبين', 'لحج', 'الضالع',
    'تعز', 'الحديدة', 'مأرب', 'الجوف', 'صعدة', 'البيضاء', 'إب', 'حجة',
    'ريمة', 'ذمار', 'المحويت', 'عمران', 'صنعاء',
]


class Command(BaseCommand):
    help = 'Seed Buildings A, B, C, D (656 beds), 324 returning residents, 12 maintenance beds (320 vacant), and 1,000 freshmen applicants.'

    def handle(self, *args, **options):
        call_command('seed_housing')
        rng = random.Random(20262027)
        pw_hash = make_password('Student#2026')

        with transaction.atomic():
            br_male = HousingBranch.objects.get(code='BR-MALE')
            yr_prev = HousingYear.objects.get(name='2025/2026م')
            yr_cur = HousingYear.objects.get(name='2026/2027م')
            sup_user = User.objects.filter(username='sup_b1').first()
            admin_user = User.objects.filter(username='admissions').first()

            # Clean old male buildings & rebuild exact A, B, C, D architecture!
            # Preserve demo student 202610001 and re-seat him cleanly in Building A Room A101 Bed B1!
            HousingApplication.objects.filter(branch=br_male).exclude(student__university_id='202610001').delete()
            Residence.objects.filter(branch=br_male).delete()
            Student.objects.filter(eligible_branch=br_male).exclude(university_id='202610001').delete()
            User.objects.filter(role=Role.Code.STUDENT, username__startswith='23').delete()
            User.objects.filter(role=Role.Code.STUDENT, username__startswith='25').delete()
            User.objects.filter(role=Role.Code.STUDENT, username__startswith='26').delete()
            Building.objects.filter(branch=br_male).delete()

            br_male.capacity = 656
            br_male.save(update_fields=['capacity'])
            HousingYearBranch.objects.update_or_create(
                academic_year=yr_cur,
                branch=br_male,
                defaults={
                    'total_capacity': 656,
                    'freshmen_capacity': 320,
                    'renewal_capacity': 324,
                },
            )

            # 1. Create 4 Male Buildings: A, B, C, D
            # Each Building: 3 Floors, 74 regular 2-bed rooms (148 beds) + 4 K-rooms of 4 beds (16 beds) = 78 rooms & 164 beds!
            # Across 4 buildings: 312 rooms & 656 beds!
            all_beds = []
            buildings_map = {}
            for letter in ('A', 'B', 'C', 'D'):
                bldg = Building.objects.create(
                    branch=br_male,
                    code=f'BLD-{letter}',
                    name=f'مبنى {letter}',
                    floors_count=3,
                    supervisor=sup_user,
                    notes='74 غرفة مزدوجة (شخصين) + 4 غرف K كبيرة (4-5 طلاب) = 78 غرفة و 164 سريراً',
                )
                buildings_map[letter] = bldg
                floors = {}
                for fn in (1, 2, 3):
                    floors[fn] = Floor.objects.create(building=bldg, floor_number=fn, name=f'الطابق {fn}')

                rooms_to_create = []
                # 74 Regular 2-bed rooms: Floor 1 (24 rooms), Floor 2 (25 rooms), Floor 3 (25 rooms)
                per_floor_counts = [(1, 24), (2, 25), (3, 25)]
                for fn, cnt in per_floor_counts:
                    for r_idx in range(1, cnt + 1):
                        rooms_to_create.append(Room(
                            building=bldg,
                            floor=floors[fn],
                            room_number=f'{letter}{fn}{r_idx:02d}',
                            capacity=2,
                            max_hosting_extra_capacity=0,
                            notes='غرفة قياسية مزدوجة (شخصان)',
                        ))
                # 4 Large K-rooms per building (2 on Floor 2, 2 on Floor 3 — capacity 4, max extra 1 -> 4-5 students)
                for k_idx, fn in [(1, 2), (2, 2), (3, 3), (4, 3)]:
                    rooms_to_create.append(Room(
                        building=bldg,
                        floor=floors[fn],
                        room_number=f'{letter}-K{k_idx}',
                        capacity=4,
                        max_hosting_extra_capacity=1,
                        notes='غرفة K كبيرة (تتسع لـ 4 إلى 5 طلاب)',
                    ))

                Room.objects.bulk_create(rooms_to_create)
                created_rooms = list(Room.objects.filter(building=bldg).order_by('id'))
                beds_batch = []
                for rm in created_rooms:
                    for bi in range(1, rm.capacity + 1):
                        beds_batch.append(Bed(room=rm, bed_number=f'B{bi}', status=Bed.Status.AVAILABLE))
                Bed.objects.bulk_create(beds_batch)
                bldg_beds = list(Bed.objects.filter(room__building=bldg).select_related('room__building').order_by('id'))
                # Mark last 3 beds in each building as MAINTENANCE (3 * 4 = 12 maintenance beds)
                maint_ids = [b.id for b in bldg_beds[-3:]]
                Bed.objects.filter(id__in=maint_ids).update(status=Bed.Status.MAINTENANCE)
                for b in bldg_beds[:-3]:
                    all_beds.append(b)

            # Now `all_beds` has 656 - 12 = 644 operational beds!
            # Occupy 324 beds with Returning Students from previous years (1 demo student 202610001 + 323 returning students)
            # Leaving EXACTLY 644 - 324 = 320 vacant beds for the 1,000 Freshmen Applicants!
            occupied_beds_pool = all_beds[:324]

            # Re-seat demo active student 202610001 in bed #0 (Building A, Room A101, Bed B1)
            st_demo = Student.objects.filter(university_id='202610001').first()
            app_demo = HousingApplication.objects.filter(student=st_demo).first()
            if st_demo:
                b0 = occupied_beds_pool[0]
                b0.status = Bed.Status.OCCUPIED
                b0.save(update_fields=['status'])
                res_demo = Residence.objects.create(
                    academic_year=yr_cur,
                    student=st_demo,
                    application=app_demo,
                    branch=br_male,
                    building=b0.room.building,
                    room=b0.room,
                    bed=b0,
                    status=Residence.Status.ACTIVE,
                    key_received=True,
                    activated_at=timezone.now(),
                )
                BedAssignment.objects.create(residency=res_demo, building=b0.room.building, room=b0.room, bed=b0, is_current=True)
                HousingCard.objects.create(
                    residency=res_demo,
                    card_number='CARD-2026-0001',
                    student_barcode='202610001',
                    status=HousingCard.Status.ACTIVE,
                )

            # Bulk-create 323 Returning Residents from Previous Years (occupying beds 1..323)
            ret_users = []
            for i in range(1, 324):
                col_code, _, _, _ = COLLEGES[i % len(COLLEGES)]
                cohort = '23' if i % 2 == 0 else '25'
                uid = f'{cohort}{col_code}0{i:04d}'
                fn = rng.choice(FIRST_NAMES)
                ln = rng.choice(FAMILY_NAMES)
                ret_users.append(User(
                    username=uid,
                    password=pw_hash,
                    first_name=fn,
                    last_name=ln,
                    role=Role.Code.STUDENT,
                    phone_number=f'77{rng.randint(1000000, 9999999)}',
                    is_active=True,
                ))
            User.objects.bulk_create(ret_users, batch_size=500)
            ret_users_db = list(User.objects.filter(username__in=[u.username for u in ret_users]).order_by('id'))

            ret_students = []
            for idx, u in enumerate(ret_users_db, start=1):
                fn2 = rng.choice(FIRST_NAMES)
                fn3 = rng.choice(FIRST_NAMES)
                full = f'{u.first_name} {fn2} {fn3} {u.last_name}'
                gov = rng.choice(ELIGIBLE_GOVERNORATES)
                ret_students.append(Student(
                    user=u,
                    university_id=u.username,
                    national_id=f'0102{idx:07d}',
                    full_name=full,
                    gender=Student.Gender.MALE,
                    phone=u.phone_number,
                    governorate=gov,
                    permanent_address=f'{gov} — المركز',
                    eligible_branch=br_male,
                ))
            Student.objects.bulk_create(ret_students, batch_size=500)
            ret_students_db = list(Student.objects.filter(user__in=ret_users_db).order_by('id'))

            ret_acads = []
            ret_prev_res = []
            ret_cur_res = []
            ret_cards = []
            bed_ids_to_occupy = []
            for idx, st in enumerate(ret_students_db, start=1):
                _, col_name, dept, maj = COLLEGES[idx % len(COLLEGES)]
                ret_acads.append(AcademicRecord(
                    student=st,
                    academic_year=yr_cur,
                    college=col_name,
                    department=dept,
                    major=maj,
                    level=rng.choice(['المستوى الثاني', 'المستوى الثالث', 'المستوى الرابع']),
                    study_system='GENERAL',
                    gpa=Decimal(str(round(rng.uniform(72.0, 96.0), 2))),
                    enrollment_status='مقيد منتظم',
                    transcript_status='ناجح ومنقول',
                    passed_academic_year=True,
                    saar_reference=f'SAAR-OLD-{st.university_id}',
                ))
                bed_obj = occupied_beds_pool[idx]
                bed_ids_to_occupy.append(bed_obj.id)
                # Historical closed residency from 2025/2026 + renewed active residency in 2026/2027
                ret_prev_res.append(Residence(
                    academic_year=yr_prev,
                    student=st,
                    branch=br_male,
                    building=bed_obj.room.building,
                    room=bed_obj.room,
                    bed=bed_obj,
                    status=Residence.Status.HISTORICAL,
                    key_received=True,
                ))
                ret_cur_res.append(Residence(
                    academic_year=yr_cur,
                    student=st,
                    branch=br_male,
                    building=bed_obj.room.building,
                    room=bed_obj.room,
                    bed=bed_obj,
                    status=Residence.Status.ACTIVE,
                    key_received=True,
                    activated_at=timezone.now(),
                ))

            Bed.objects.filter(id__in=bed_ids_to_occupy).update(status=Bed.Status.OCCUPIED)
            AcademicRecord.objects.bulk_create(ret_acads, batch_size=500)
            Residence.objects.bulk_create(ret_prev_res, batch_size=500)
            Residence.objects.bulk_create(ret_cur_res, batch_size=500)

            cur_res_db = list(Residence.objects.filter(academic_year=yr_cur, student__in=ret_students_db).select_related('student').order_by('id'))
            for r in cur_res_db:
                ret_cards.append(HousingCard(
                    residency=r,
                    card_number=f'CARD-2026-R{r.id:04d}',
                    student_barcode=r.student.university_id,
                    status=HousingCard.Status.ACTIVE,
                ))
            HousingCard.objects.bulk_create(ret_cards, batch_size=500)

            # Verify exact vacant beds == 320!
            vacant_now = Bed.objects.filter(room__building__branch=br_male, status=Bed.Status.AVAILABLE).count()
            assert vacant_now == 320, f'Expected 320 vacant beds, got {vacant_now}'

            # 2. Bulk-create 1,000 Freshmen Applicants competing for the 320 seats!
            fresh_users = []
            fresh_specs = []
            for i in range(1, 1001):
                col_code, col_name, dept, maj = COLLEGES[i % len(COLLEGES)]
                sys_flag = '0' if rng.random() < 0.82 else '3'
                study_sys = 'GENERAL' if sys_flag == '0' else 'PARALLEL'
                uid = f'26{col_code}{sys_flag}{i:04d}'
                fn1 = rng.choice(FIRST_NAMES)
                fn2 = rng.choice(FIRST_NAMES)
                fn3 = rng.choice(FIRST_NAMES)
                ln = rng.choice(FAMILY_NAMES)
                full = f'{fn1} {fn2} {fn3} {ln}'

                # Intentional realistic eligibility rejections (~110 out of 1,000):
                # - 55 applicants from Capital ('أمانة العاصمة')
                # - 40 applicants with GPA < 65%
                # - 15 applicants with non-regular SAAR enrollment ('مؤجل فصل دراسي')
                if i <= 55:
                    gov = 'أمانة العاصمة'
                    gpa = round(rng.uniform(75.0, 95.0), 2)
                    enr = 'مقيد منتظم'
                elif i <= 95:
                    gov = rng.choice(ELIGIBLE_GOVERNORATES)
                    gpa = round(rng.uniform(56.0, 64.5), 2)
                    enr = 'مقيد منتظم'
                elif i <= 110:
                    gov = rng.choice(ELIGIBLE_GOVERNORATES)
                    gpa = round(rng.uniform(72.0, 88.0), 2)
                    enr = 'مؤجل قيد في سار'
                else:
                    gov = rng.choice(ELIGIBLE_GOVERNORATES)
                    gpa = round(rng.uniform(66.0, 99.5), 2)
                    enr = 'مقيد منتظم'

                fresh_users.append(User(
                    username=uid,
                    password=pw_hash,
                    first_name=fn1,
                    last_name=ln,
                    role=Role.Code.STUDENT,
                    phone_number=f'77{rng.randint(1000000, 9999999)}',
                    is_active=True,
                ))
                fresh_specs.append((uid, full, col_name, dept, maj, study_sys, gov, gpa, enr))

            User.objects.bulk_create(fresh_users, batch_size=500)
            fresh_user_map = {u.username: u for u in User.objects.filter(username__in=[x[0] for x in fresh_specs])}

            fresh_students = []
            for idx, (uid, full, col_name, dept, maj, study_sys, gov, gpa, enr) in enumerate(fresh_specs, start=1):
                u = fresh_user_map[uid]
                fresh_students.append(Student(
                    user=u,
                    university_id=uid,
                    national_id=f'0126{idx:07d}',
                    full_name=full,
                    gender=Student.Gender.MALE,
                    phone=u.phone_number,
                    governorate=gov,
                    permanent_address=f'{gov} — المديرية',
                    eligible_branch=br_male,
                ))
            Student.objects.bulk_create(fresh_students, batch_size=500)
            fresh_student_map = {s.university_id: s for s in Student.objects.filter(university_id__in=[x[0] for x in fresh_specs])}

            fresh_acads = []
            for uid, full, col_name, dept, maj, study_sys, gov, gpa, enr in fresh_specs:
                st = fresh_student_map[uid]
                fresh_acads.append(AcademicRecord(
                    student=st,
                    academic_year=yr_cur,
                    college=col_name,
                    department=dept,
                    major=maj,
                    level='المستوى الأول',
                    study_system=study_sys,
                    gpa=Decimal(str(gpa)),
                    enrollment_status=enr,
                    transcript_status='مستجد — ثانوية عامة معتمدة في سار',
                    saar_reference=f'SAAR-2026-{uid}',
                    is_verified_from_saar=True,
                ))
            AcademicRecord.objects.bulk_create(fresh_acads, batch_size=500)
            fresh_acad_map = {a.student_id: a for a in AcademicRecord.objects.filter(student__in=fresh_student_map.values())}

            fresh_apps = []
            fresh_guardians = []
            for idx, (uid, full, col_name, dept, maj, study_sys, gov, gpa, enr) in enumerate(fresh_specs, start=1):
                st = fresh_student_map[uid]
                fresh_guardians.append(Guardian(
                    student=st,
                    role_type=Guardian.RoleType.GUARDIAN,
                    full_name=f'ولي أمر {st.full_name}',
                    relationship='أب',
                    phone=f'77{rng.randint(1000000, 9999999)}',
                ))
                fresh_apps.append(HousingApplication(
                    application_number=f'SU-2026-M{idx:04d}',
                    application_type=HousingApplication.AppType.FRESHMAN,
                    submission_channel=HousingApplication.Channel.PORTAL,
                    academic_year=yr_cur,
                    branch=br_male,
                    student=st,
                    academic_snapshot=fresh_acad_map[st.id],
                    status=HousingApplication.Status.DOCS_VERIFIED,
                    submitted_by=st.user,
                ))
            Guardian.objects.bulk_create(fresh_guardians, batch_size=500)
            HousingApplication.objects.bulk_create(fresh_apps, batch_size=500)

            created_apps = list(HousingApplication.objects.filter(application_number__startswith='SU-2026-M').only('id'))
            docs_bulk = []
            for a in created_apps:
                docs_bulk.append(Document(application_id=a.id, doc_type='ID_FRONT', title='البطاقة الشخصية — أمام', status=Document.Status.APPROVED))
                docs_bulk.append(Document(application_id=a.id, doc_type='ID_BACK', title='البطاقة الشخصية — خلف', status=Document.Status.APPROVED))
                docs_bulk.append(Document(application_id=a.id, doc_type='ID_SELFIE', title='صورة سيلفي مع البطاقة', status=Document.Status.APPROVED))
            Document.objects.bulk_create(docs_bulk, batch_size=1000)

            # 3. Execute the Automated Merit & Eligibility Engine across all 1,000 applicants for the 320 seats!
            batch = run_merit_batch_for_branch(br_male, seats_limit=320, waitlist_quota=150, actor=admin_user)

        self.stdout.write(self.style.SUCCESS(
            f'DONE! Male Branch: 4 Buildings (A,B,C,D) = 312 Rooms (296x2 + 16xK4) = 656 Beds | '
            f'324 Returning Occupied + 12 Maintenance = 320 Vacant Seats | '
            f'Ranked {batch.total_candidates} Freshmen in {batch.execution_ms}ms -> '
            f'Accepted: {batch.accepted_count} (Cut-off: {batch.cutoff_score}) | '
            f'Waitlisted: {batch.waitlisted_count} (WL Cut-off: {batch.waitlist_cutoff_score}) | '
            f'Rejected Capacity: {batch.rejected_count} | Ineligible: {batch.ineligible_count}'
        ))
