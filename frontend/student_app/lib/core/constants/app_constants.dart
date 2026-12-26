class AppConstants {
  static const String appName = 'سكن جامعة صنعاء';
  static const String universityName = 'جامعة صنعاء';
  static const String universityMotto = 'الحكمة يمانية - تأسست 1970';
  static const String appSubtitle = 'نظام إدارة السكن الجامعي والاعتمادات والتوزيع القائم على المعايير';

  // مسار شعار جامعة صنعاء
  static const String universityLogo = 'assets/images/sanaa_university_logo.png';

  // أسماء الفروع
  static const String branchMale = 'السكن الطلابي الجامعي';
  static const String branchFemale = 'السكن الطالبات الجامعي';
  static const String branchOrphans = 'فرع سكن الأيتام (غير نشط)';

  // اسم المستشفى الجامعي المعتمد
  static const String hospitalName = 'مستشفى جامعة صنعاء';

  // محطات مسار القبول الثمانية
  static const List<Map<String, dynamic>> admissionPipelineSteps = [
    {
      'step': 1,
      'title': 'تقديم الطلب',
      'desc': 'إدخال البيانات ورفع الوثائق',
      'icon': 'edit_document',
    },
    {
      'step': 2,
      'title': 'تدقيق الوثائق',
      'desc': 'مراجعة موظف التسجيل والأكاديمي من سار',
      'icon': 'verified_user',
    },
    {
      'step': 3,
      'title': 'المفاضلة والترشيح',
      'desc': 'احتساب النقاط وقائمة القبول المبدئي',
      'icon': 'analytics',
    },
    {
      'step': 4,
      'title': 'الفحص الطبي',
      'desc': 'مستشفى جامعة صنعاء',
      'icon': 'medical_services',
    },
    {
      'step': 5,
      'title': 'الموافقة الأمنية',
      'desc': 'مراجعة موظف الحرس الجامعي',
      'icon': 'shield',
    },
    {
      'step': 6,
      'title': 'حافظة سار والسداد',
      'desc': 'إصدار الحافظة والتأكيد المالي من سار',
      'icon': 'receipt_long',
    },
    {
      'step': 7,
      'title': 'القبول النهائي',
      'desc': 'اعتماد لجنة القبول بعد اكتمال الشروط',
      'icon': 'how_to_reg',
    },
    {
      'step': 8,
      'title': 'تخصيص السرير والبطاقة',
      'desc': 'اعتماد وحدة نظم المعلومات واستلام الغرفة',
      'icon': 'bed',
    },
  ];

  // أنواع الإجازات
  static const List<String> leaveTypes = [
    'إجازة نهاية الأسبوع (خميس وجمعة)',
    'إجازة سنوية / عطلة رسمية',
    'إجازة علاجية أو مرضية',
    'إجازة طارئة / ظروف خاصة',
  ];

  // أنواع الوثائق الإلزامية
  static const List<Map<String, String>> requiredDocuments = [
    {'id': 'national_id', 'title': 'البطاقة الشخصية / استبيان إلكتروني', 'type': 'PDF / صورة'},
    {'id': 'uni_card', 'title': 'البطاقة الجامعية أو إشعار القبول بسار', 'type': 'PDF / صورة'},
    {'id': 'high_school', 'title': 'شهادة الثانوية العامة المعتمدة', 'type': 'PDF / صورة'},
    {'id': 'housing_form', 'title': 'استمارة طلب التسكين الموقعة والتعهد', 'type': 'PDF'},
    {'id': 'guardian_id', 'title': 'بطاقة ولي الأمر / الوكيل (للطالبات)', 'type': 'PDF / صورة'},
  ];
}
