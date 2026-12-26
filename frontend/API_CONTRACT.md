# عقد الربط البرمجي لواجهات المشروع (`Frontend ↔ Backend API Contract`)

هذا المجلد (`frontend/`) يحتوي على **كامل واجهات المستخدم (100% Frontend)** لمنظومة إدارة السكن الجامعي بجامعة صنعاء، مقسماً إلى:

1. **`frontend/student_app/`**: تطبيق الطالب المتكامل (Flutter — يعمل على Android, iOS, Windows, Web) بـ 25 شاشة متجاوبة مع **وضع مزدوج ذكي**:
   - **وضع الربط المباشر بالخادم (`Live API Mode`)**: يتصل بأي رابط خادم يحدده المستخدم من زر **«إعدادات API»** في أعلى شاشة الدخول دون تعديل الكود.
   - **الوضع التجريبي التفاعلي المستقل (`Standalone Demo Mode`)**: يعمل بضغطة زر بدون الحاجة لتشغيل الخادم لعرض وتجربة كافة الشاشات والعمليات.
2. **`frontend/web_portal/`**: قوالب وأصول منصة الويب الكاملة (`templates/` بـ 45 قالباً + `static/` شاملة جميع مكتبات `Bootstrap 5.3.3 RTL`، `Bootstrap Icons`، خط `Cairo`، `QRCode`، `JsBarcode`، و`html2pdf` مضمّنة محلياً للعمل **100% بدون إنترنت**).

---

## كيف يقوم مطور الـ `backend/` بالربط عند استلام `SAAR API` من جامعة صنعاء؟

### 1. نقطة تغيير تكامل نظام سار (`SAAR API`)
في مجلد `backend/apps/integrations/services/saar_gateway.py`:
- الدالة `fetch_academic_profile(university_id)` مسؤولة عن جلب القيد الأكاديمي للطالب من سار.
- الدالة `sync_voucher_from_saar(application)` مسؤولة عن جلب/مزامنة حافظة الرسوم الصادرة من سار.
- الدالة `refresh_voucher_status_from_saar(voucher)` مسؤولة عن التحقق من حالة السداد من سار.
- عند استلام مفاتيح ورابط `SAAR API` الرسمي من وحدة نظم المعلومات بجامعة صنعاء، يكفي استبدال وضع `MOCK_ADAPTER` باستدعاء HTTP الحقيقي داخل هذه الدوال الثلاث، وستنعكس البيانات فوراً في كافة واجهات الويب وتطبيق Flutter دون تعديل سطر واحد في `frontend/`!

### 2. نقاط النهاية المعتمدة لتطبيق الطالب (`/api/v1/`)

جميع الطلبات المحمية ترسل الترويسة:
```http
Authorization: Bearer <JWT_ACCESS_TOKEN>
Content-Type: application/json; charset=utf-8
```

| المسار (`Endpoint`) | الطريقة | الوظيفة |
|---|---|---|
| `/api/v1/health/` | `GET` | فحص جاهزية الخادم واسم العام السكني المفتوح (مستخدم في زر Ping بشاشة الدخول) |
| `/api/v1/auth/login/` | `POST` | تسجيل الدخول بـ `university_id` + `password` وإرجاع `access` و`refresh` وحقل `user.must_change_password` |
| `/api/v1/auth/forgot-password/` | `POST` | إرسال رسالة طلب تغيير كلمة المرور (`university_id`, `phone`, `target_authority`: `ALL` / `STUDENT_AFFAIRS` / `HOUSING_DIRECTOR` / `BRANCH_DIRECTOR`, `note`) لإعادتها إلى `123456` وإشعار الطالب |
| `/api/v1/auth/forgot-password/` | `GET` | متابعة حالة الطلب وعرض الإشعار المرسل للطالب (`?university_id=...&phone=...`) |
| `/api/v1/auth/change-password/` | `POST` | تغيير كلمة المرور ذاتياً للطالب (`current_password`, `new_password`, `confirm_password`) وإلغاء حالة الكلمة المؤقتة `123456` |
| `/api/v1/auth/refresh/` | `POST` | تجديد رمز `JWT` |
| `/api/v1/student/dashboard/` | `GET` | الحمولة الموحدة لكافة بيانات الطالب، الطلب، المراحل `1..8`، البطاقة، الإقامة، الإجازات، التصاريح، المخالفات، العهد، التظلمات، والإشعارات |
| `/api/v1/student/saar-preview/` | `GET` | معاينة القيد الأكاديمي من نظام سار قبل إرسال الطلب |
| `/api/v1/student/applications/` | `POST` | تقديم طلب تسكين مستجد (`FRESHMEN`) أو تجديد (`RENEWAL`) |
| `/api/v1/student/documents/<id>/upload/` | `POST` | رفع/استبدال ملف وثيقة (`Multipart` أو `file_base64` + `filename`) |
| `/api/v1/student/vouchers/<id>/sync/` | `POST` | استعلام فوري عن حالة سداد الحافظة من نظام سار |
| `/api/v1/student/vouchers/<id>/exception-receipt/` | `POST` | إرفاق إيصال سداد ورقي استثنائي للمطابقة |
| `/api/v1/student/waitlist/<id>/respond/` | `POST` | تأكيد (`CONFIRM`) أو اعتذار (`DECLINE`) عن مقعد مرشح من قائمة الانتظار |
| `/api/v1/student/leaves/` | `POST` | تقديم طلب إجازة سكنية |
| `/api/v1/student/late-permits/` | `POST` | تقديم طلب تصريح عودة متأخرة |
| `/api/v1/student/appeals/` | `POST` | رفع تظلم رسمي لشؤون الطلاب |
| `/api/v1/student/hosting/` | `POST` | تقديم طلب استضافة طرف ثالث في الغرفة |
| `/api/v1/student/hosting/approvals/<id>/respond/` | `POST` | موافقة/رفض زميل الغرفة على طلب الاستضافة |
| `/api/v1/student/transfers/` | `POST` | تقديم طلب مناقلة غرفة أو سرير |
| `/api/v1/student/personal-items/` | `POST` | التصريح بمتعلق أو جهاز شخصي |
| `/api/v1/student/card-loss-report/` | `POST` | بلاغ فقدان أو تلف بطاقة السكن |
| `/api/v1/student/cancel/<kind>/<id>/` | `POST` | سحب/إلغاء طلب معلق قبل البت الإداري (`leave`, `permit`, `transfer`, `hosting`, `personal-item`) |
| `/api/v1/student/notifications/<id>/read/` | `POST` | تعليم إشعار كمقروء |
| `/api/v1/student/notifications/read-all/` | `POST` | تعليم جميع الإشعارات كمقروءة |
