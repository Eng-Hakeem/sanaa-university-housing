# قاعدة بيانات منظومة السكن الجامعي — جامعة صنعاء (`db/`)

هذا المجلد مستقل تماماً عن كلٍ من `frontend/` و`backend/`، ومُجهّز لبناء الـ **Backend** من الصفر بأي إطار عمل يفضّله مطور الـ Backend (`Django REST`, `FastAPI`, `Node.js / NestJS`, `Laravel`, `ASP.NET Core`, أو `Spring Boot`) مع الربط المباشر بنظام **سار (`SAAR API`)** التابع لوحدة نظم المعلومات بجامعة صنعاء.

---

## محتويات المجلد

| الملف | الوصف والاستخدام |
|---|---|
| `schema.sql` | المخطط الكامل للجداول والعلاقات والقيود والفهارس (`PostgreSQL 18 - 3NF`) **منزوعاً منه جداول إطار العمل الداخلية**، مناسب لبناء Backend جديد من الصفر بأي لغة برمجة. |
| `seed_data.sql` | البيانات المرجعية والتجريبية بصيغة `INSERT INTO ... (columns)` قياسية (الأدوار، الفروع، المباني، الغرف، الأسرة، العام السكني ورسومه، تسعيرات الغرامات، وحسابات التجربة). |
| `full_backup.sql` | نسخة احتياطية شاملة (`Schema + Data`) لاستعادة قاعدة البيانات كاملةً بأمر واحد. |

---

## طريقة تهيئة أو استعادة قاعدة البيانات (`PostgreSQL`)

```powershell
# 1. إنشاء قاعدة البيانات (إن لم تكن موجودة)
createdb -U postgres -E UTF8 sanaa_student_housing

# الخيار (أ): بناء الهيكل النظيف فقط ثم إدراج البيانات المرجعية (لبناء Backend من الصفر)
psql -U postgres -d sanaa_student_housing -f db/schema.sql
psql -U postgres -d sanaa_student_housing -f db/seed_data.sql

# الخيار (ب): استعادة النسخة الكاملة مباشرة
psql -U postgres -d sanaa_student_housing -f db/full_backup.sql
```

---

## خريطة وحدات الجداول الرئيسية

1. **الحسابات والصلاحيات والنطاقات المكانية (`accounts_*`):**
   - `accounts_user`, `accounts_role`, `accounts_permission`, `accounts_rolepermission`, `accounts_userrole` (عزل الصلاحيات على مستوى شامل `GLOBAL` أو فرع `BRANCH` أو مبنى `BUILDING`، مع حقل `must_change_password` لإلزام الطالب بتغيير كلمة المرور الافتراضية `123456`).
2. **الحوكمة والأعوام السكنية والمرافق والتسعير (`governance_*`):**
   - `governance_branch`, `governance_building`, `governance_room`, `governance_bed`, `governance_academicyear` (شاملة `freshmen_fee_amount` و`renewal_fee_amount`), `governance_housingyearbranch`, `governance_applicationperiod`, `governance_admissionpolicy`, `governance_announcement`.
3. **الطلاب والقبول والمفاضلة وقوائم الانتظار (`admissions_*`):**
   - `admissions_student`, `admissions_academicsnapshot` (لقطة القيد المجلوبة من `SAAR API`), `admissions_studentcontactperson`, `admissions_studentcontactrole` (ولي الأمر والوكيل), `admissions_application`, `admissions_applicationdocument`, `admissions_documentversion`, `admissions_waitlistentry`.
4. **التكاملات الجامعية الخارجية (`integrations_*`):**
   - `integrations_saarhafitharecord` (حوافظ رسوم السكن الصادرة والمسددة عبر `SAAR API`), `integrations_medicalcase` & `integrations_medicalresult` (مستشفى الكويت الجامعي), `integrations_securitycase` & `integrations_securitydecision` (الحرس الجامعي), `integrations_grievanceappeal` (تظلمات شؤون الطلاب).
5. **التشغيل السكني اليومي (`operations_*`):**
   - `operations_residency`, `operations_housingcardrecord`, `operations_housingcardglobaltheme`, `operations_dailyattendance`, `operations_leavetype`, `operations_leaverequest`, `operations_latepermit`, `operations_roomtransferrequest`, `operations_guesthostingrequest`, `operations_guestresidentapproval`, `operations_custodyitem`, `operations_violation`, `operations_violationyearfee` (تسعيرة الغرامات لكل عام سكني), `operations_evictionclearance`, `operations_studentpersonalitem`, `operations_guardiancontactlog`.
6. **التدقيق الرقابي والإشعارات والوثائق الرسمية (`audit_reports_*`):**
   - `audit_reports_auditlog` (سجل تدقيق غير قابل للحذف أو التعديل), `audit_reports_notification` (شاملة رسائل طلبات تغيير كلمة المرور الواردة لشؤون الطلاب / مدير الإسكان / مدير الفرع والإشعارات المرسلة للطالب), `audit_reports_issuedofficialdocument`.

> **عقد الربط مع الواجهات (`Frontend`):** راجع الملف [../frontend/API_CONTRACT.md](../frontend/API_CONTRACT.md) لمعرفة مسارات `REST API` وحقول `JSON` التي يتوقعها تطبيق الطالب وواجهات الويب.
