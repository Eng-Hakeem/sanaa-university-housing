import os
from decimal import Decimal
from django.apps import AppConfig
from django.db.models.signals import post_migrate


DEFAULT_GOVERNORATE_SCORES = [
    ('سقطرى', 1300, 100, False),
    ('المهرة', 1200, 92, False),
    ('حضرموت', 850, 65, False),
    ('شبوة', 540, 42, False),
    ('أبين', 430, 33, False),
    ('عدن', 380, 29, False),
    ('لحج', 350, 27, False),
    ('تعز', 260, 20, False),
    ('الضالع', 250, 19, False),
    ('صعدة', 240, 18, False),
    ('الحديدة', 230, 18, False),
    ('البيضاء', 220, 17, False),
    ('إب', 190, 15, False),
    ('الجوف', 180, 14, False),
    ('مأرب', 175, 13, False),
    ('ريمة', 160, 12, False),
    ('حجة', 130, 10, False),
    ('المحويت', 110, 8, False),
    ('ذمار', 100, 8, False),
    ('عمران', 55, 4, False),
    ('صنعاء', 40, 3, False),
    ('أمانة العاصمة', 0, 0, True),
]

DEFAULT_COLLEGE_SCORES = [
    ('كلية الطب والعلوم الصحية', 'الطب البشري', 100, 'سريري / تطبيقي'),
    ('كلية طب الأسنان', 'طب الأسنان', 97, 'سريري / تطبيقي'),
    ('كلية الصيدلة', 'الصيدلة', 95, 'سريري / تطبيقي'),
    ('كلية الهندسة', 'الهندسة', 92, 'عملي / هندسي'),
    ('كلية الحاسوب وتكنولوجيا المعلومات', 'الحاسوب', 90, 'تطبيقي / تقني'),
    ('كلية البترول والموارد الطبيعية', 'البترول', 87, 'عملي / هندسي'),
    ('كلية العلوم', 'العلوم', 86, 'معملي / تطبيقي'),
    ('كلية الزراعة والأغذية والبيئة', 'الزراعة', 80, 'ميداني / تطبيقي'),
    ('كلية الإعلام', 'الإعلام', 78, 'تطبيقي'),
    ('كلية التجارة والاقتصاد', 'التجارة', 75, 'نظري'),
    ('كلية الشريعة والقانون', 'الشريعة', 74, 'نظري'),
    ('كلية اللغات', 'اللغات', 73, 'نظري'),
    ('كلية التربية', 'التربية', 72, 'نظري'),
    ('كلية الآداب والعلوم الإنسانية', 'الآداب', 70, 'نظري'),
]

DEFAULT_BONUS_CRITERIA = [
    ('ORPHAN', 'يتيم الأبوين (حالة اجتماعية أولى بالرعاية)', Decimal('6.00'), True),
    ('DISABILITY', 'ذوو الإعاقة والاحتياجات الطبية الخاصة', Decimal('6.00'), True),
    ('SOCIAL_WELFARE', 'أسرة أشد احتياجاً (مشترك بالضمان الاجتماعي)', Decimal('4.00'), True),
    ('TOP_EXCELLENCE', 'أوائل الجمهورية / تفوق علمي استثنائي', Decimal('3.00'), True),
]


def bootstrap_fresh_database(sender, **kwargs):
    """
    Runs automatically after `migrate` on ANY fresh empty database:
    1. Creates the 12 standard RBAC roles.
    2. Creates a default System Super-Admin (`admin` / `Admin@12345`) ONLY when no staff user exists yet.
    3. Initializes SystemConfiguration + dynamic Governorate, College, and Social Bonus scoring tables.
    """
    from apps.accounts.models import Role, User
    from apps.core.models import SystemConfiguration
    from apps.governance.models import (
        CollegeScoringRule,
        GovernorateScoringRule,
        HousingBranch,
        MeritBonusCriterion,
    )
    from apps.operations.models import LeaveType, ViolationType

    try:
        for code, label in Role.Code.choices:
            Role.objects.get_or_create(
                code=code,
                defaults={
                    'name': label,
                    'is_external_party': code in {'HOSPITAL_STAFF', 'SECURITY_STAFF'},
                },
            )

        cfg, _ = SystemConfiguration.objects.get_or_create(
            id=1,
            defaults={
                'university_name': os.environ.get('UNIVERSITY_NAME', 'جامعة صنعاء'),
                'housing_department_name': os.environ.get('HOUSING_DEPT_NAME', 'إدارة السكن الجامعي'),
                'host_city_name': os.environ.get('UNIVERSITY_HOST_CITY', 'أمانة العاصمة'),
                'setup_completed': HousingBranch.objects.exists(),
            },
        )
        if HousingBranch.objects.exists() and not cfg.setup_completed:
            cfg.setup_completed = True
            cfg.save(update_fields=['setup_completed'])

        # Auto-create default Super-Admin ONLY if the database has zero staff/admin accounts!
        if not User.objects.exclude(role=Role.Code.STUDENT).exists():
            default_user = os.environ.get('DEFAULT_ADMIN_USER', 'admin')
            default_pass = os.environ.get('DEFAULT_ADMIN_PASSWORD', 'Admin@12345')
            admin_u = User.objects.create_superuser(
                username=default_user,
                email=os.environ.get('DEFAULT_ADMIN_EMAIL', 'admin@university.edu.ye'),
                password=default_pass,
                first_name='مسؤول',
                last_name='تأسيس النظام',
                role=Role.Code.SYS_ADMIN,
                job_title='المسؤول العام لتأسيس وإدارة السكن الجامعي',
            )
            sys_role = Role.objects.filter(code=Role.Code.SYS_ADMIN).first()
            if sys_role:
                from apps.accounts.models import UserRole
                UserRole.objects.get_or_create(user=admin_u, role=sys_role, defaults={'is_primary': True})

        if not GovernorateScoringRule.objects.exists():
            GovernorateScoringRule.objects.bulk_create([
                GovernorateScoringRule(name=n, distance_km=km, distance_points=pts, is_local_excluded=excl)
                for n, km, pts, excl in DEFAULT_GOVERNORATE_SCORES
            ])

        if not CollegeScoringRule.objects.exists():
            CollegeScoringRule.objects.bulk_create([
                CollegeScoringRule(name=n, keyword=kw, priority_points=pts, study_nature=nat)
                for n, kw, pts, nat in DEFAULT_COLLEGE_SCORES
            ])

        if not MeritBonusCriterion.objects.exists():
            MeritBonusCriterion.objects.bulk_create([
                MeritBonusCriterion(code=c, name=n, bonus_points=pts, requires_document=req)
                for c, n, pts, req in DEFAULT_BONUS_CRITERIA
            ])

        if not LeaveType.objects.exists():
            LeaveType.objects.bulk_create([
                LeaveType(code='WEEKEND', name='إجازة نهاية أسبوع / عائلية', max_days=4),
                LeaveType(code='MEDICAL', name='إجازة مرضية / علاجية', max_days=14),
                LeaveType(code='TRAVEL', name='إجازة سفر للمحافظة', max_days=10),
            ])

        if not ViolationType.objects.exists():
            ViolationType.objects.bulk_create([
                ViolationType(code='CURFEW_LATE', name='تأخر متكرر بعد إغلاق البوابة بدون تصريح', severity='LOW', default_fine_amount=Decimal('1500')),
                ViolationType(code='ASSET_DAMAGE', name='إتلاف عهدة أو ممتلكات الغرفة السكنية', severity='HIGH', default_fine_amount=Decimal('5000')),
                ViolationType(code='UNAUTH_HOSTING', name='استضافة غير مصرح بها داخل الغرفة', severity='HIGH', default_fine_amount=Decimal('4000')),
            ])
    except Exception:
        # Ignore during partial intermediate migrations before all tables exist
        pass


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'

    def ready(self):
        post_migrate.connect(bootstrap_fresh_database, sender=self)
