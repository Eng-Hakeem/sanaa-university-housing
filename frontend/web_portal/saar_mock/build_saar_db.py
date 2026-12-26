"""
Builds `saar_students_db.json` — simulated SAAR Central Academic Registry JSON dataset.
1) Extracts all 73 real Computer Science Level 4 students from `source/cs_level4_students.xlsx`.
2) Decodes university ID structure:
   - First 2 digits (YY): Enrollment year (e.g. 20 -> 2020/2021, 23 -> 2023/2024, 24 -> 2024/2025, 25 -> 2025/2026, 26 -> 2026/2027)
   - Next 2 digits (CC): College code (e.g. 16 -> كلية الحاسوب وتكنولوجيا المعلومات)
   - 5th digit (S): Admission track / study system (0 -> النظام العام, 3/4 -> النظام الموازي / النفقة الخاصة)
3) Generates additional realistic students (Male & Female, Freshmen & Upper levels) across Sana'a University colleges
   following the exact same YY + CC + S + NNN convention.
"""

import hashlib
import json
import pathlib
import openpyxl

HERE = pathlib.Path(__file__).resolve().parent
XLSX_PATH = HERE / 'source' / 'cs_level4_students.xlsx'
OUT_JSON = HERE / 'saar_students_db.json'

COLLEGE_CATALOG = {
    '11': {
        'college': 'كلية الطب والعلوم الصحية',
        'departments': [
            ('قسم الطب البشري', 'طب عام وجراحة', 6),
            ('قسم المختبرات الطبية', 'مختبرات طبية', 4),
        ],
    },
    '12': {
        'college': 'كلية طب الأسنان',
        'departments': [
            ('قسم طب وجراحة الفم والأسنان', 'طب وجراحة الفم والأسنان', 5),
        ],
    },
    '13': {
        'college': 'كلية الصيدلة',
        'departments': [
            ('قسم الصيدلة السريرية', 'دكتور صيدلي', 5),
            ('قسم العلوم الصيدلانية', 'صيدلة عامة', 5),
        ],
    },
    '14': {
        'college': 'كلية الهندسة',
        'departments': [
            ('قسم الهندسة المدنية', 'هندسة مدنية', 5),
            ('قسم الهندسة الكهربائية', 'هندسة قوى واتصالات', 5),
            ('قسم هندسة الميكاترونكس', 'هندسة ميكاترونكس', 5),
            ('قسم الهندسة المعمارية', 'هندسة معمارية', 5),
        ],
    },
    '16': {
        'college': 'كلية الحاسوب وتكنولوجيا المعلومات',
        'departments': [
            ('قسم علوم الحاسوب', 'علوم الحاسوب', 4),
            ('قسم تقنية المعلومات', 'تقنية المعلومات', 4),
            ('قسم نظم المعلومات', 'نظم المعلومات وحوسبة الأعمال', 4),
            ('قسم الأمن السيبراني والشبكات', 'أمن سيبراني وشبكات', 4),
        ],
    },
    '17': {
        'college': 'كلية العلوم',
        'departments': [
            ('قسم الكيمياء', 'كيمياء تطبيقية', 4),
            ('قسم الفيزياء', 'فيزياء عامة', 4),
            ('قسم الرياضيات', 'رياضيات بحتة وحاسوبية', 4),
        ],
    },
    '18': {
        'college': 'كلية التجارة والاقتصاد',
        'departments': [
            ('قسم المحاسبة والمراجعة', 'محاسبة', 4),
            ('قسم إدارة الأعمال', 'إدارة أعمال', 4),
            ('قسم العلوم المالية والمصرفية', 'علوم مالية ومصرفية', 4),
        ],
    },
    '19': {
        'college': 'كلية الشريعة والقانون',
        'departments': [
            ('قسم القانون العام والخاص', 'شريعة وقانون', 4),
        ],
    },
    '20': {
        'college': 'كلية اللغات',
        'departments': [
            ('قسم اللغة الإنجليزية والترجمة', 'ترجمة ولغة إنجليزية', 4),
        ],
    },
    '21': {
        'college': 'كلية البترول والموارد الطبيعية',
        'departments': [
            ('قسم هندسة النفط والغاز', 'هندسة نفط وغاز', 5),
            ('قسم الجيولوجيا البيئية والتطبيقية', 'جيولوجيا تطبيقية', 4),
        ],
    },
}

GOVERNORATES = [
    ('تعز', ['القاهرة', 'المظفر', 'صبر الموادم', 'الشمايتين', 'الحجرية']),
    ('إب', ['الظهار', 'المشنة', 'يريم', 'جبلة', 'بعدان']),
    ('حضرموت', ['المكلا', 'سيئون', 'تريم', 'الشحر']),
    ('الحديدة', ['الحوك', 'الميناء', 'باجل', 'بيت الفقيه', 'زبيد']),
    ('ذمار', ['مدينة ذمار', 'عنس', 'جهران', 'وصاب العالي']),
    ('حجة', ['مدينة حجة', 'عبس', 'المحابشة', 'كحلان']),
    ('عمران', ['مدينة عمران', 'خمر', 'ريدة', 'ثلاء']),
    ('البيضاء', ['مدينة البيضاء', 'رداع', 'السوادية']),
    ('عدن', ['كريتر', 'المنصورة', 'الشيخ عثمان', 'خور مكسر']),
    ('الضالع', ['مدينة الضالع', 'قعطبة', 'دمت']),
    ('مأرب', ['مدينة مأرب', 'الوادي', 'حريب']),
    ('المحويت', ['مدينة المحويت', 'شبام كوكبان', 'الطويلة']),
    ('ريمة', ['الجبين', 'كسمة', 'السلفية']),
    ('صعدة', ['مدينة صعدة', 'سحار', 'مجز']),
    ('لحج', ['الحوطة', 'تبن', 'يافع']),
    ('أبين', ['زنجبار', 'خنفر', 'لودر']),
    ('شبوة', ['عتق', 'بيحان', 'نصيب']),
    ('صنعاء', ['خولان', 'بني مطر', 'همدان', 'سنحان']),
]

BLOOD_TYPES = ['O+', 'A+', 'B+', 'AB+', 'O-', 'A-', 'B-']

LEVEL_NAMES = {
    1: 'المستوى الأول',
    2: 'المستوى الثاني',
    3: 'المستوى الثالث',
    4: 'المستوى الرابع',
    5: 'المستوى الخامس',
    6: 'المستوى السادس',
}


def det_int(seed_str: str, mod: int) -> int:
    h = int(hashlib.sha256(seed_str.encode('utf-8')).hexdigest()[:12], 16)
    return h % mod


def derive_guardian_name(full_name: str) -> str:
    parts = [p.strip() for p in full_name.split() if p.strip()]
    # Handle compound first names like "تاج الدين", "سيف الدين", "نورالدين", "سيد احمد"
    if len(parts) >= 2 and parts[1] in {'الدين', 'الله'}:
        rest = parts[2:]
    else:
        rest = parts[1:]
    if len(rest) >= 3:
        return ' '.join(rest)
    if len(rest) == 2:
        return f"{rest[0]} عبدالله {rest[1]}"
    if len(rest) == 1:
        return f"{rest[0]} محمد علي"
    return f"محمد أحمد {parts[-1] if parts else 'العامري'}"


def build_student_record(
    uni_id: str,
    full_name: str,
    gender: str = 'ذكر',
    override_level: str | None = None,
    override_dept: tuple[str, str] | None = None,
    override_gov: str | None = None,
    source_tag: str = 'GENERATED_SAAR',
) -> dict:
    uni_id = str(uni_id).strip()
    yy = uni_id[:2]
    cc = uni_id[2:4]
    track_digit = uni_id[4:5] if len(uni_id) >= 5 else '0'

    enroll_year_num = 2000 + int(yy) if yy.isdigit() else 2026
    enroll_academic_year = f"{enroll_year_num}/{enroll_year_num + 1}م"

    col_info = COLLEGE_CATALOG.get(cc, COLLEGE_CATALOG['16'])
    college_name = col_info['college']
    depts = col_info['departments']

    if override_dept:
        dept_name, major_name = override_dept
    else:
        d_idx = det_int(uni_id + ':dept', len(depts))
        dept_name, major_name, _ = depts[d_idx]

    if override_level:
        level_name = override_level
    else:
        # Derive level from enrollment year relative to 2026/2027
        diff = max(1, min(5, 2027 - enroll_year_num))
        level_name = LEVEL_NAMES.get(diff, 'المستوى الأول')

    study_system = 'GENERAL' if track_digit == '0' else 'PARALLEL'
    study_system_display = 'النظام العام (تنافسي)' if study_system == 'GENERAL' else 'النظام الموازي / النفقة الخاصة'

    if override_gov:
        gov_name = override_gov
        dirs = dict(GOVERNORATES).get(gov_name, ['المركز'])
        dir_name = dirs[det_int(uni_id + ':dir', len(dirs))]
    else:
        g_idx = det_int(uni_id + ':gov', len(GOVERNORATES))
        gov_name, dirs = GOVERNORATES[g_idx]
        dir_name = dirs[det_int(uni_id + ':dir', len(dirs))]

    gpa = round(76.5 + (det_int(uni_id + ':gpa', 2150) / 100.0), 2)
    hs_gpa = round(80.0 + (det_int(uni_id + ':hsgpa', 1850) / 100.0), 2)

    nat_prefix = '01010' if gender == 'ذكر' else '01020'
    national_id = f"{nat_prefix}{det_int(uni_id + ':nid', 900000) + 100000}"
    phone_prefix = ['77', '78', '73', '71'][det_int(uni_id + ':pp', 4)]
    phone = f"{phone_prefix}{det_int(uni_id + ':ph', 9000000) + 1000000}"

    guardian_name = derive_guardian_name(full_name)
    guardian_phone = f"77{det_int(uni_id + ':gph', 9000000) + 1000000}"
    guardian_national_id = f"01010{det_int(uni_id + ':gnid', 900000) + 100000}"

    birth_year = enroll_year_num - 19 if level_name != 'المستوى الرابع' else 2003
    birth_month = (det_int(uni_id + ':bm', 12) + 1)
    birth_day = (det_int(uni_id + ':bd', 27) + 1)
    birth_date = f"{birth_year}-{birth_month:02d}-{birth_day:02d}"

    blood_type = BLOOD_TYPES[det_int(uni_id + ':bt', len(BLOOD_TYPES))]
    is_female = (gender == 'أنثى')
    branch_id = 2 if is_female else 1
    branch_name = 'فرع سكن الطالبات الجامعي' if is_female else 'فرع سكن الطلاب الجامعي'

    return {
        'university_id': uni_id,
        'full_name': full_name.strip(),
        'gender': gender,
        'is_female': is_female,
        'national_id': national_id,
        'birth_date': birth_date,
        'blood_type': blood_type,
        'phone': phone,
        'governorate': gov_name,
        'directorate': dir_name,
        'address': f"محافظة {gov_name} — مديرية {dir_name}",
        'enrollment_year_code': yy,
        'enrollment_academic_year': enroll_academic_year,
        'college_code': cc,
        'college': college_name,
        'department': dept_name,
        'major': major_name,
        'level': level_name,
        'study_system': study_system,
        'study_system_display': study_system_display,
        'gpa': gpa,
        'high_school_gpa': hs_gpa,
        'enrollment_status': 'مقيد منتظم',
        'financial_clearance_saar': True,
        'eligible_branch_id': branch_id,
        'eligible_branch_name': branch_name,
        'guardian_name': guardian_name,
        'guardian_relationship': 'أب',
        'guardian_phone': guardian_phone,
        'guardian_national_id': guardian_national_id,
        'source': source_tag,
    }


def main():
    students: dict[str, dict] = {}

    # 1. Load all 73 real CS Level 4 students from uploaded Excel sheet
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)
    ws = wb.worksheets[0]
    excel_count = 0
    for row in ws.iter_rows(min_row=3, values_only=True):
        raw_id, raw_name = row[1], row[2]
        if not raw_id or not raw_name:
            continue
        uid = str(int(raw_id) if isinstance(raw_id, (int, float)) else raw_id).strip()
        name = ' '.join(str(raw_name).strip().split())
        note_text = str(row[3] or '')
        override_gov = None
        if 'محافظة اب' in note_text or 'إب' in note_text:
            override_gov = 'إب'
        elif 'خولان' in note_text:
            override_gov = 'صنعاء'

        rec = build_student_record(
            uni_id=uid,
            full_name=name,
            gender='ذكر',
            override_level='المستوى الرابع',
            override_dept=('قسم علوم الحاسوب', 'علوم الحاسوب'),
            override_gov=override_gov,
            source_tag='CS4_BATCH_1448',
        )
        students[uid] = rec
        excel_count += 1

    # 2. Generate realistic Male Freshmen & Multi-Level students across colleges (YY + CC + S + NNN)
    male_generated_specs = [
        # Freshmen 26 (2026/2027) - Computer Faculty (16)
        ('26160001', 'أسامة عبدالرحمن محمد القباطي', 'المستوى الأول', ('قسم علوم الحاسوب', 'علوم الحاسوب')),
        ('26160002', 'بشار فؤاد عبدالله الحمادي', 'المستوى الأول', ('قسم الأمن السيبراني والشبكات', 'أمن سيبراني وشبكات')),
        ('26160003', 'حذيفة طارق علي السقاف', 'المستوى الأول', ('قسم تقنية المعلومات', 'تقنية المعلومات')),
        ('26160004', 'ريان نبيل قاسم المخلافي', 'المستوى الأول', ('قسم نظم المعلومات', 'نظم المعلومات وحوسبة الأعمال')),
        ('26164015', 'صهيب منصور يحيى الأكوع', 'المستوى الأول', ('قسم علوم الحاسوب', 'علوم الحاسوب')),
        ('26164022', 'عمران خالد سعيد باوزير', 'المستوى الأول', ('قسم الأمن السيبراني والشبكات', 'أمن سيبراني وشبكات')),
        # Freshmen 26 - Medicine (11), Dentistry (12), Pharmacy (13), Engineering (14), Petroleum (21), Commerce (18), Law (19)
        ('26110005', 'أكرم عبدالكريم محمد باعباد', 'المستوى الأول', ('قسم الطب البشري', 'طب عام وجراحة')),
        ('26110012', 'صفوان عبدالباسط قاسم العريقي', 'المستوى الأول', ('قسم الطب البشري', 'طب عام وجراحة')),
        ('26114030', 'معاذ فيصل أحمد الجفري', 'المستوى الأول', ('قسم المختبرات الطبية', 'مختبرات طبية')),
        ('26120008', 'إياد عبدالحكيم غالب المقطري', 'المستوى الأول', ('قسم طب وجراحة الفم والأسنان', 'طب وجراحة الفم والأسنان')),
        ('26124019', 'يزن صادق عبده الشرجبي', 'المستوى الأول', ('قسم طب وجراحة الفم والأسنان', 'طب وجراحة الفم والأسنان')),
        ('26130014', 'غمدان حميد محسن الوصابي', 'المستوى الأول', ('قسم الصيدلة السريرية', 'دكتور صيدلي')),
        ('26134027', 'نبراس عادل عبدالله الحضرمي', 'المستوى الأول', ('قسم العلوم الصيدلانية', 'صيدلة عامة')),
        ('26140009', 'الحارث محمد صالح العولقي', 'المستوى الأول', ('قسم الهندسة المدنية', 'هندسة مدنية')),
        ('26140021', 'مهند عبداللطيف حسن الأصبحي', 'المستوى الأول', ('قسم هندسة الميكاترونكس', 'هندسة ميكاترونكس')),
        ('26144045', 'سلمان جمال عبده الدبعي', 'المستوى الأول', ('قسم الهندسة المعمارية', 'هندسة معمارية')),
        ('26140063', 'باسل عبدالوهاب يحيى المتوكل', 'المستوى الأول', ('قسم الهندسة الكهربائية', 'هندسة قوى واتصالات')),
        ('26170011', 'راضي عبدربه علي المرادي', 'المستوى الأول', ('قسم الكيمياء', 'كيمياء تطبيقية')),
        ('26180033', 'وجدي عبدالسلام محمد بن شملان', 'المستوى الأول', ('قسم المحاسبة والمراجعة', 'محاسبة')),
        ('26184071', 'فهد عبدالمغني قاسم الحكيمي', 'المستوى الأول', ('قسم العلوم المالية والمصرفية', 'علوم مالية ومصرفية')),
        ('26190017', 'عاصم مطهر يحيى الشامي', 'المستوى الأول', ('قسم القانون العام والخاص', 'شريعة وقانون')),
        ('26200024', 'أنس عبدالقوي سعيد اليافعي', 'المستوى الأول', ('قسم اللغة الإنجليزية والترجمة', 'ترجمة ولغة إنجليزية')),
        ('26210006', 'ماجد سالم عمر الكثيري', 'المستوى الأول', ('قسم هندسة النفط والغاز', 'هندسة نفط وغاز')),
        ('26214018', 'تركي ناصر أحمد الشبواني', 'المستوى الأول', ('قسم الجيولوجيا البيئية والتطبيقية', 'جيولوجيا تطبيقية')),
        # Level 2 & Level 3 samples (25xxxx & 24xxxx across other colleges)
        ('25160044', 'عبدالعزيز منير غالب السامعي', 'المستوى الثاني', ('قسم الأمن السيبراني والشبكات', 'أمن سيبراني وشبكات')),
        ('25164110', 'مروان شوقي أحمد البعداني', 'المستوى الثاني', ('قسم تقنية المعلومات', 'تقنية المعلومات')),
        ('25140028', 'شهاب الدين طلال محمد العنسي', 'المستوى الثاني', ('قسم الهندسة المدنية', 'هندسة مدنية')),
        ('25110007', 'همام عبدالرحيم علي القديمي', 'المستوى الثاني', ('قسم الطب البشري', 'طب عام وجراحة')),
        ('24140088', 'جلال الدين فهد صالح الحبيشي', 'المستوى الثالث', ('قسم هندسة الميكاترونكس', 'هندسة ميكاترونكس')),
        ('24110035', 'عبدالسلام توفيق حسن الكثيري', 'المستوى الثالث', ('قسم الطب البشري', 'طب عام وجراحة')),
    ]

    for uid, name, lvl, dept in male_generated_specs:
        students[uid] = build_student_record(
            uni_id=uid,
            full_name=name,
            gender='ذكر',
            override_level=lvl,
            override_dept=dept,
            source_tag='GENERATED_SAAR_MALE',
        )

    # 3. Generate realistic Female Freshmen & Multi-Level students (for Female Housing Branch testing too!)
    female_generated_specs = [
        ('26160201', 'بلقيس عبدالرحمن محمد الأهدل', 'المستوى الأول', ('قسم علوم الحاسوب', 'علوم الحاسوب')),
        ('26160202', 'سمية خالد عبدالله المقطري', 'المستوى الأول', ('قسم الأمن السيبراني والشبكات', 'أمن سيبراني وشبكات')),
        ('26164215', 'روان فؤاد قاسم الحكيمي', 'المستوى الأول', ('قسم نظم المعلومات', 'نظم المعلومات وحوسبة الأعمال')),
        ('26110205', 'ماريا عبدالكريم أحمد باصرة', 'المستوى الأول', ('قسم الطب البشري', 'طب عام وجراحة')),
        ('26110211', 'تسنيم محمد يحيى المتوكل', 'المستوى الأول', ('قسم الطب البشري', 'طب عام وجراحة')),
        ('26120208', 'سارة نبيل عبده الشرجبي', 'المستوى الأول', ('قسم طب وجراحة الفم والأسنان', 'طب وجراحة الفم والأسنان')),
        ('26130214', 'أروى طارق علي السقاف', 'المستوى الأول', ('قسم الصيدلة السريرية', 'دكتور صيدلي')),
        ('26140219', 'ندى منصور صالح العريقي', 'المستوى الأول', ('قسم الهندسة المعمارية', 'هندسة معمارية')),
        ('26170204', 'هبة الله عادل حسن الصبري', 'المستوى الأول', ('قسم الكيمياء', 'كيمياء تطبيقية')),
        ('26180225', 'إشراق عبدالسلام محمد الجند', 'المستوى الأول', ('قسم المحاسبة والمراجعة', 'محاسبة')),
        ('26200230', 'ريم عبدالقادر سعيد اليافعي', 'المستوى الأول', ('قسم اللغة الإنجليزية والترجمة', 'ترجمة ولغة إنجليزية')),
        ('25160240', 'آية جمال عبده الحميري', 'المستوى الثاني', ('قسم تقنية المعلومات', 'تقنية المعلومات')),
        ('24160255', 'شيماء وليد أحمد النعمان', 'المستوى الرابع', ('قسم علوم الحاسوب', 'علوم الحاسوب')),
    ]

    for uid, name, lvl, dept in female_generated_specs:
        students[uid] = build_student_record(
            uni_id=uid,
            full_name=name,
            gender='أنثى',
            override_level=lvl,
            override_dept=dept,
            source_tag='GENERATED_SAAR_FEMALE',
        )

    payload = {
        'meta': {
            'system_name': 'قاعدة بيانات محاكاة نظام سار المركزي — جامعة صنعاء (SAAR Mock JSON Registry)',
            'id_format_rule': 'YY (عام القيد: 20..26) + CC (رمز الكلية: 11 الطب، 12 الأسنان، 13 الصيدلة، 14 الهندسة، 16 الحاسوب، 17 العلوم، 18 التجارة، 19 الشريعة، 20 اللغات، 21 البترول) + S (0 عام / 3-4 موازي) + NNN (تسلسلي)',
            'total_students': len(students),
            'cs_level4_real_batch_count': excel_count,
            'generated_multi_college_count': len(students) - excel_count,
            'college_codes': {k: v['college'] for k, v in COLLEGE_CATALOG.items()},
        },
        'students': students,
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Generated {OUT_JSON} with {len(students)} students ({excel_count} from CS4 Excel + {len(students) - excel_count} generated).")


if __name__ == '__main__':
    main()
