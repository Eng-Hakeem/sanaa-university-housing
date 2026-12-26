import '../models/student_model.dart';
import '../models/application_model.dart';
import '../models/housing_card_model.dart';
import '../models/request_models.dart';

class MockData {
  // طالب في السكن الطلابي الجامعي (الحساب الرئيسي)
  static final StudentModel maleStudent = StudentModel(
    universityId: '44102938',
    nationalId: '01010098765',
    fullName: 'سيد احمد حسين الغيلي',
    gender: 'ذكر',
    college: 'كلية الحاسوب وتكنولوجيا المعلومات',
    major: 'هندسة برمجيات',
    level: 'المستوى الرابع (بكالوريوس)',
    gpa: '89.75% (ممتاز)',
    enrollmentStatus: 'مقيد منتظم (سار)',
    governorate: 'محافظة إب - بعدان',
    address: 'إب - عزلة بني منصور - قرية دار الحصن',
    phone: '777123456',
    email: 'sayed.alghaili@su.edu.ye',
    bloodType: 'O+',
    branchName: 'السكن الطلابي الجامعي',
    photoUrl: 'assets/images/student_male.png',
    guardian: GuardianModel(
      fullName: 'أحمد حسين محسن صوفان',
      nationalId: '01010023456',
      relation: 'الوالد',
      phone: '771234888',
      governorate: 'إب',
      nationalCardImage: 'card_guardian_sample.jpg',
    ),
    proxy: ProxyModel(
      fullName: 'أحمد حسين محسن صوفان',
      nationalId: '01010023456',
      phone: '771234888',
      relation: 'الوالد',
      isGuardian: true,
      canPickUp: true,
      canAuthorizeLeave: true,
      isEmergencyContact: true,
    ),
  );

  // طالبة في سكن الزهراء (كلية الطب) مع بيانات ولي الأمر والوكيل
  static final StudentModel femaleStudent = StudentModel(
    universityId: '44208761',
    nationalId: '02020084321',
    fullName: 'أروى صادق عبدالله الشامي',
    gender: 'أنثى',
    college: 'كلية الطب والعلوم الصحية',
    major: 'طب بشري وجراحة',
    level: 'المستوى الثالث (بكالوريوس)',
    gpa: '92.40% (ممتاز مع مرتبة الشرف)',
    enrollmentStatus: 'مقيد منتظم (سار)',
    governorate: 'محافظة تعز - التربة',
    address: 'تعز - الشمايتين - مدينة التربة',
    phone: '771987654',
    email: 'arwa.alshami@su.edu.ye',
    bloodType: 'A+',
    branchName: 'السكن الطالبات الجامعي',
    guardian: GuardianModel(
      fullName: 'أحمد حسين محسن صوفان',
      nationalId: '02010034567',
      relation: 'الوالد',
      phone: '777889900',
      governorate: 'تعز',
      nationalCardImage: 'card_guardian_sample.jpg',
    ),
    proxy: ProxyModel(
      fullName: 'أحمد حسين محسن صوفان',
      nationalId: '02010034567',
      phone: '777889900',
      relation: 'الوالد (الوكيل المعتمد)',
      isGuardian: true,
      canPickUp: true,
      canAuthorizeLeave: true,
      isEmergencyContact: true,
    ),
    emergencyContacts: [
      EmergencyContactModel(name: 'أحمد صوفان (الوالد)', relation: 'أب', phone: '777889900', isPrimary: true),
      EmergencyContactModel(name: 'د. حكيم علي شمس الدين (العم)', relation: 'عم', phone: '773456789', isPrimary: false),
    ],
    approvedVisitors: [
      VisitorModel(name: 'أحمد حسين محسن صوفان', relation: 'الوالد', phone: '777889900', nationalId: '02010034567'),
      VisitorModel(name: 'فاطمة محمد الأهدل', relation: 'الوالدة', phone: '772112233', nationalId: '02010098765'),
    ],
  );

  // طلب تسكين في مرحلة بانتظار السداد المالي (المحطة 6)
  static final HousingApplicationModel sampleApplication = HousingApplicationModel(
    id: 'APP-2026-08492',
    studentId: '44102938',
    academicYear: '2026/2027م',
    applicationType: 'تسكين مستجد',
    status: 'بانتظار سداد حافظة سار',
    currentStep: 6, // في مرحلة سداد الحافظة
    submissionDate: DateTime(2026, 8, 12),
    score: 87.5,
    scoreBreakdown: {
      'البعد الجغرافي (إب)': 35.0,
      'المعدل التراكمي (89.75%)': 32.5,
      'أولوية الكلية (حاسوب)': 20.0,
    },
    documents: [
      DocumentItemModel(
        id: 'doc-1',
        title: 'البطاقة الشخصية وجهين',
        type: 'PDF',
        fileUrl: 'national_id.pdf',
        status: 'معتمد',
        uploadedAt: DateTime(2026, 8, 12),
      ),
      DocumentItemModel(
        id: 'doc-2',
        title: 'البطاقة الجامعية (سار)',
        type: 'Image',
        fileUrl: 'university_card.png',
        status: 'معتمد',
        uploadedAt: DateTime(2026, 8, 12),
      ),
      DocumentItemModel(
        id: 'doc-3',
        title: 'شهادة الثانوية العامة',
        type: 'PDF',
        fileUrl: 'highschool.pdf',
        status: 'معتمد',
        uploadedAt: DateTime(2026, 8, 12),
      ),
      DocumentItemModel(
        id: 'doc-4',
        title: 'استمارة التسكين والتعهد',
        type: 'PDF',
        fileUrl: 'housing_agreement.pdf',
        status: 'معتمد',
        uploadedAt: DateTime(2026, 8, 13),
      ),
    ],
    medicalCheck: MedicalCheckModel(
      status: 'لائق',
      hospitalName: 'مستشفى جامعة صنعاء',
      checkDate: DateTime(2026, 8, 18),
      doctorNotes: 'اجتياز الفحص الطبي السريري والصدر والمخبري بنجاح',
    ),
    securityCheck: SecurityCheckModel(
      status: 'موافقة',
      reviewerName: 'إدارة الحرس الجامعي - مبنى الرئاسة',
      reviewDate: DateTime(2026, 8, 20),
      notes: 'تمت المراجعة والاعتماد والموافقة على التسكين',
    ),
    hafitha: HafithaModel(
      hafithaNumber: 'SAR-2026-904128',
      amount: 45000.0,
      academicYear: '2026/2027م',
      issueDate: DateTime(2026, 8, 21),
      expiryDate: DateTime(2026, 9, 30),
      status: 'بانتظار السداد',
      paymentChannel: '',
      paymentConfirmedDate: null,
      saarTransactionRef: '',
    ),
    allocatedBed: AllocatedBedModel(
      buildingName: 'مبنى الفاروق (ب)',
      floorNumber: 'الطابق الثاني',
      roomNumber: 'الغرفة 204',
      bedNumber: 'السرير رقم (3)',
      allocatedDate: DateTime(2026, 8, 25),
      approvedBy: 'وحدة نظم المعلومات - م. محمد الاهنومي',
    ),
  );

  // بطاقة السكن الجامعي الفاخرة
  static final HousingCardModel sampleCard = HousingCardModel(
    cardNumber: 'SU-HOU-2026-08492',
    studentName: 'سيد احمد حسين الغيلي',
    universityId: '44102938',
    nationalId: '01010098765',
    college: 'الحاسوب وتكنولوجيا المعلومات',
    major: 'هندسة برمجيات',
    branchName: 'السكن الطلابي الجامعي',
    buildingName: 'مبنى الفاروق (ب)',
    roomNumber: '204',
    bedNumber: '3',
    academicYear: '2026/2027م',
    issueDate: DateTime(2026, 8, 25),
    expiryDate: DateTime(2027, 7, 30),
    cardStatus: 'نشطة ومفعلة',
    qrCodePayload: 'SU-HOU|44102938|سيد احمد حسين الغيلي|B2-204-3|2026/2027|ACTIVE',
    barcode: '441029382026',
  );

  // قائمة الإجازات
  static final List<LeaveRequestModel> sampleLeaves = [
    LeaveRequestModel(
      id: 'LV-2026-102',
      leaveType: 'إجازة نهاية الأسبوع (خميس وجمعة)',
      startDate: DateTime(2026, 9, 3),
      endDate: DateTime(2026, 9, 5),
      reason: 'زيارة الأهل في محافظة إب',
      destinationAddress: 'إب - بعدان - بني منصور',
      status: 'معتمد',
      submittedAt: DateTime(2026, 9, 1),
      approvedBy: 'مدير الفرع - أ. سلطان العباسي',
    ),
    LeaveRequestModel(
      id: 'LV-2026-088',
      leaveType: 'إجازة علاجية أو مرضية',
      startDate: DateTime(2026, 8, 15),
      endDate: DateTime(2026, 8, 17),
      reason: 'مراجعة عيادة الأسنان المركزية',
      destinationAddress: 'صنعاء - شارع حدة',
      status: 'معتمد',
      submittedAt: DateTime(2026, 8, 14),
      approvedBy: 'مدير الفرع',
    ),
  ];

  // قائمة التصاريح
  static final List<LatePermitModel> samplePermits = [
    LatePermitModel(
      id: 'LATE-2026-44',
      expectedDate: DateTime(2026, 9, 8),
      expectedTime: '10:30 مساءً',
      reason: 'معمل برمجة إضافي في الكلية لمشروع التخرج',
      status: 'معتمد',
      qrCode: 'LATE|44102938|2026-09-08|22:30|APPROVED',
      submittedAt: DateTime(2026, 9, 7),
    ),
  ];

  // قائمة العهد المسلمة
  static final List<CustodyItemModel> sampleCustody = [
    CustodyItemModel(
      id: 'CUST-01',
      itemName: 'سرير حديد جامعي دور واحد + مرتبة طبية',
      itemCode: 'BED-FAR-204-3',
      condition: 'ممتاز',
      assignedDate: DateTime(2026, 8, 25),
      buildingSupervisor: 'مشرف المبنى - أ. عبدالرحمن القوسي',
    ),
    CustodyItemModel(
      id: 'CUST-02',
      itemName: 'خزانة ملابس حديدية مفردة مع المفتاح',
      itemCode: 'CAB-FAR-204-3',
      condition: 'ممتاز',
      assignedDate: DateTime(2026, 8, 25),
      buildingSupervisor: 'أ. عبدالرحمن القوسي',
    ),
    CustodyItemModel(
      id: 'CUST-03',
      itemName: 'مكتب دراسي خشبي مع كرسي دوار',
      itemCode: 'DSK-FAR-204-3',
      condition: 'جيد جداً',
      assignedDate: DateTime(2026, 8, 25),
      buildingSupervisor: 'أ. عبدالرحمن القوسي',
    ),
    CustodyItemModel(
      id: 'CUST-04',
      itemName: 'مفتاح الغرفة الأصلي (الغرفة 204)',
      itemCode: 'KEY-204',
      condition: 'أصلي سليم',
      assignedDate: DateTime(2026, 8, 25),
      buildingSupervisor: 'أ. عبدالرحمن القوسي',
    ),
  ];

  // كشف الحضور والغياب (الشهر الجاري)
  static List<AttendanceRecordModel> getMonthlyAttendance() {
    final now = DateTime.now();
    return List.generate(7, (index) {
      final date = now.subtract(Duration(days: index));
      if (index == 2) {
        return AttendanceRecordModel(
          date: date,
          status: 'في إجازة معتمدة',
          supervisorName: 'نظام السكن آلياً (إجازة سارية)',
          notes: 'إجازة نهاية الأسبوع مصرحة',
        );
      } else {
        return AttendanceRecordModel(
          date: date,
          status: 'حاضر',
          supervisorName: 'أ. عبدالرحمن القوسي',
          notes: 'تثبيت حضور بالبصمة/الكشف المسائي',
        );
      }
    });
  }

  // قائمة الإعلانات والتعاميم الرسمية
  static final List<Map<String, dynamic>> announcements = [
    {
      'title': 'بدء استقبال طلبات تسكين المستجدين للعام الجامعي 2026/2027م',
      'date': '2026/08/10',
      'category': 'إعلان رسمي',
      'content': 'تعلن نيابة شؤون الطلاب وإدارة الإسكان الجامعي عن فتح باب القبول عبر البوابة والتطبيق لجميع كليات جامعة صنعاء.',
      'priority': 'هام',
    },
    {
      'title': 'مواعيد الفحص الطبي في مستشفى جامعة صنعاء',
      'date': '2026/08/15',
      'category': 'الفحص الطبي',
      'content': 'على الطلاب المقبولين مبدئياً التوجه لعيادات الفحص الطبي المخصصة بمستشفى جامعة صنعاء مصطحبين إشعار القبول والبطاقة.',
      'priority': 'عاجل',
    },
    {
      'title': 'تعليمات تسليم العهد وتفعيل بطاقات السكن الذكية',
      'date': '2026/08/25',
      'category': 'التشغيل والتسكين',
      'content': 'يرجى مراجعة مشرف المبنى لاستلام مفاتيح الغرف وتوقيع استمارة الجرد واستلام البطاقة السكنية.',
      'priority': 'إرشادي',
    },
  ];

  // قائمة التظلمات والاعتراضات الرسمية
  static final List<AppealModel> sampleAppeals = [
    AppealModel(
      id: 'APL-2026-012',
      appealType: 'اعتراض على نتيجة الفحص الطبي',
      targetDecision: 'إعادة تقييم نتيجة فحص الصدر والعيون',
      reason: 'أرفقت تقريراً طبياً معتمداً من المستشفى يفيد بسلامة اللياقة العامة وزوال العارض الصحي المؤقت.',
      status: 'مقبول (إحالة لإعادة الفحص)',
      decisionReason: 'بناءً على التقرير الطبي المرفق تقرر قبول التظلم وإعادة الفحص لدى استشاري مستشفى جامعة صنعاء.',
      decidedBy: 'مسؤول النظام / نيابة شؤون الطلاب',
      submittedAt: DateTime(2026, 8, 19),
      decidedAt: DateTime(2026, 8, 20),
      attachments: ['medical_report_hospital.pdf', 'prescription_clearance.jpg'],
    ),
    AppealModel(
      id: 'APL-2026-008',
      appealType: 'اعتراض على نقاط المفاضلة الجغرافية',
      targetDecision: 'احتساب نقاط بعد المسافة (محافظة إب)',
      reason: 'تم احتساب نقطة مديرية المركز بدلاً من عزلة بني منصور الريفية النائية مما أنقص 5 درجات في المفاضلة.',
      status: 'مقبول ومعدل',
      decisionReason: 'تم مراجعة إثبات السكن الريفي وتعديل درجة المفاضلة من 82.5 إلى 87.5 واعتماد القبول المبدئي.',
      decidedBy: 'لجنة القبول وشؤون الطلاب',
      submittedAt: DateTime(2026, 8, 14),
      decidedAt: DateTime(2026, 8, 15),
      attachments: ['local_council_certificate.pdf'],
    ),
  ];

  // قائمة الأغراض والمتعلقات الشخصية للطالب (المسجلة عند الدخول)
  static final List<PersonalItemModel> samplePersonalItems = [
    PersonalItemModel(
      id: 'PITEM-01',
      itemName: 'حاسوب محمول (Laptop HP Pavilion 15)',
      itemCategory: 'أجهزة إلكترونية ودراسية',
      serialNumber: 'CND-882910-HP',
      condition: 'ممتاز',
      registeredAt: DateTime(2026, 8, 25),
      notes: 'للاستخدام الأكاديمي والبرمجي الشخصي',
    ),
    PersonalItemModel(
      id: 'PITEM-02',
      itemName: 'طابعة ليزرية كانون (Canon i-Sensys)',
      itemCategory: 'أجهزة إلكترونية ودراسية',
      serialNumber: 'CN-401992',
      condition: 'جيد جداً',
      registeredAt: DateTime(2026, 8, 25),
      notes: 'لطباعة البحوث ومشاريع الكلية',
    ),
    PersonalItemModel(
      id: 'PITEM-03',
      itemName: 'غلاية ماء كهربائية صغيرة (Kettle 1.5L)',
      itemCategory: 'أجهزة شخصية مسموحة',
      serialNumber: 'KT-99120',
      condition: 'ممتاز (مطابقة للمواصفات الآمنة)',
      registeredAt: DateTime(2026, 8, 25),
      notes: 'مطابقة للائحة السلامة الكهربائية في الغرف',
    ),
  ];

  // سجل إجراء الدخول واستلام الغرفة والمفتاح
  static final CheckinRecordModel sampleCheckinRecord = CheckinRecordModel(
    id: 'CHK-2026-08492',
    checkinDate: DateTime(2026, 8, 25, 10, 30),
    keyReceived: true,
    roomInspected: true,
    custodyConfirmed: true,
    processedBy: 'مشرف المبنى - أ. عبدالرحمن القوسي',
    notes: 'تم فحص محتويات الغرفة (204) والسرير رقم (3) وتسليم المفتاح الأصلي والبطاقة بحضور الطالب.',
  );

  // استدعاءات أولياء الأمور والوكلاء
  static final List<GuardianSummonsModel> sampleGuardianSummons = [
    GuardianSummonsModel(
      id: 'SUM-2026-041',
      summonsFor: 'ولي الأمر (محمد أحمد علي الحيمي)',
      contactPersonName: 'محمد أحمد علي الحيمي',
      contactPhone: '771234888',
      reason: 'جلسة إرشادية وتوقيع تعهد اللائحة السكنية المشتركة لمستجدي كلية الحاسوب.',
      appointmentDate: DateTime(2026, 8, 28),
      appointmentTime: '10:00 صباحاً',
      status: 'تم الحضور والمقابلة',
      outcomeNotes: 'حضر ولي الأمر وتم توقيع التعهد وإطلاعه على أنظمة وضوابط الإقامة ومواعيد البوابة.',
      issuedBy: 'إدارة الإسكان الطلابي - شؤون الطلاب',
      issuedAt: DateTime(2026, 8, 24),
    ),
  ];

  // الإشعارات التفاعلية
  static final List<NotificationItemModel> sampleNotifications = [
    NotificationItemModel(
      id: 'NOTIF-01',
      title: 'تم تأكيد السداد المالي بنجاح من نظام سار',
      content: 'ورد إشعار التسوية المالية للحافظة (SAR-2026-904128) بمبلغ 45,000 ريال عبر الكريمي جوال.',
      category: 'مالي',
      isRead: false,
      createdAt: DateTime.now().subtract(const Duration(hours: 2)),
      targetScreen: 'hafitha',
      actionLabel: 'عرض الحافظة',
    ),
    NotificationItemModel(
      id: 'NOTIF-02',
      title: 'صدور قرار الموافقة الأمنية من الحرس الجامعي',
      content: 'اعتمدت إدارة الحرس الجامعي معاملتك والتصريح بالإقامة في مجمع السكن للعام 2026/2027م.',
      category: 'أمني',
      isRead: false,
      createdAt: DateTime.now().subtract(const Duration(hours: 6)),
      targetScreen: 'medical_security',
      actionLabel: 'معاينة القرار',
    ),
    NotificationItemModel(
      id: 'NOTIF-03',
      title: 'تم اعتماد طلب إجازة نهاية الأسبوع',
      content: 'وافق مدير الفرع على طلب الإجازة رقم (LV-2026-102) وتم ترحيل الحالة تلقائياً لكشف الحضور.',
      category: 'إداري',
      isRead: true,
      createdAt: DateTime.now().subtract(const Duration(days: 1)),
      targetScreen: 'leaves',
      actionLabel: 'تفاصيل الإجازة',
    ),
    NotificationItemModel(
      id: 'NOTIF-04',
      title: 'صدور بطاقة السكن الذكية وتثبيت السرير',
      content: 'تم تخصيص السرير رقم (3) بالغرفة (204) مبنى الفاروق وتوليد بطاقة السكن الرقمية مع رمز QR.',
      category: 'إداري',
      isRead: true,
      createdAt: DateTime.now().subtract(const Duration(days: 2)),
      targetScreen: 'card',
      actionLabel: 'فتح البطاقة',
    ),
  ];

  // الوثائق والإفادات السكنية الرسمية
  static final List<OfficialCertificateModel> sampleCertificates = [
    OfficialCertificateModel(
      id: 'CERT-2026-001',
      title: 'إفادة سكن جامعي رسمية معتمدة',
      documentType: 'إفادة سكن رسمي',
      certificateNumber: 'SU-CERT-2026-8819',
      verificationCode: 'VRF-992018',
      academicYear: '2026/2027م',
      issueDate: DateTime(2026, 8, 26),
      hijriDate: '13 صفر 1448هـ',
      qrPayload: 'https://housing.su.edu.ye/verify/CERT-2026-8819?v=VRF-992018',
      status: 'سارية ومعتمدة رسمياً',
    ),
    OfficialCertificateModel(
      id: 'CERT-2026-002',
      title: 'عقد السكن والتعهد والانضباط باللائحة',
      documentType: 'عقد وتعهد سكني',
      certificateNumber: 'SU-AGR-2026-4402',
      verificationCode: 'VRF-440211',
      academicYear: '2026/2027م',
      issueDate: DateTime(2026, 8, 25),
      hijriDate: '12 صفر 1448هـ',
      qrPayload: 'https://housing.su.edu.ye/verify/AGR-2026-4402?v=VRF-440211',
      status: 'موقع ومعتمد',
    ),
    OfficialCertificateModel(
      id: 'CERT-2026-003',
      title: 'سند استلام العهد ومفتاح الغرفة',
      documentType: 'سند تسليم عهد',
      certificateNumber: 'SU-CUST-2026-1029',
      verificationCode: 'VRF-102984',
      academicYear: '2026/2027م',
      issueDate: DateTime(2026, 8, 25),
      hijriDate: '12 صفر 1448هـ',
      qrPayload: 'https://housing.su.edu.ye/verify/CUST-2026-1029?v=VRF-102984',
      status: 'معتمد من مشرف المبنى',
    ),
  ];

  // سجل تاريخ حالات الطلب والإصدارات
  static final List<StatusHistoryItemModel> sampleStatusHistory = [
    StatusHistoryItemModel(
      id: 'HIST-07',
      fromStatus: 'بانتظار سداد الحافظة',
      toStatus: 'مقبول نهائياً (تم تأكيد السداد)',
      stage: 'المرحلة 7: القبول النهائي',
      reason: 'ورود تأكيد السداد الإلكتروني المالي من نظام سار عبر الحافظة (SAR-2026-904128)',
      changedBy: 'نظام سار المركزي (SAR Integration Gateway)',
      changedAt: DateTime(2026, 8, 22, 14, 30),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-06',
      fromStatus: 'الموافقة الأمنية (الحرس الجامعي)',
      toStatus: 'بانتظار سداد حافظة سار',
      stage: 'المرحلة 6: الحافظة المالية',
      reason: 'اكتمال الموافقة الأمنية وإصدار الحافظة المالية آلياً من سار بمبلغ 45,000 ريال',
      changedBy: 'موظف الحرس الجامعي المعتمد',
      changedAt: DateTime(2026, 8, 20, 11, 15),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-05',
      fromStatus: 'الفحص الطبي (مستشفى جامعة صنعاء)',
      toStatus: 'الموافقة الأمنية (الحرس الجامعي)',
      stage: 'المرحلة 5: المراجعة الأمنية',
      reason: 'اجتياز الفحص الطبي بنتيجة (لائق) وإحالة المعاملة لإدارة الحرس الجامعي',
      changedBy: 'د. عادل المتوكل - مستشفى جامعة صنعاء',
      changedAt: DateTime(2026, 8, 18, 16, 45),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-04',
      fromStatus: 'مقبول مبدئياً (المفاضلة)',
      toStatus: 'الفحص الطبي (مستشفى جامعة صنعاء)',
      stage: 'المرحلة 4: الفحص الطبي',
      reason: 'اعتماد نتائج دفعة المفاضلة الآلية وترشيح الطالب للفحص الطبي بنقاط (87.5)',
      changedBy: 'لجنة القبول والمفاضلة - أ.د. رئيس اللجنة',
      changedAt: DateTime(2026, 8, 15, 13, 0),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-03',
      fromStatus: 'تدقيق الوثائق (سار)',
      toStatus: 'مقبول مبدئياً (المفاضلة)',
      stage: 'المرحلة 3: المفاضلة الآلية',
      reason: 'اكتمال تدقيق ومطابقة الوثائق واحتساب درجات المعايير',
      changedBy: 'موظف التسجيل - أ. وليد الارياني',
      changedAt: DateTime(2026, 8, 13, 10, 20),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-02',
      fromStatus: 'مسودة / قيد الإدخال',
      toStatus: 'تم التقديم وقفل البيانات',
      stage: 'المرحلة 2: تدقيق الوثائق',
      reason: 'إرسال طلب التسكين الإلكتروني وقفل البيانات للتدقيق الأكاديمي',
      changedBy: 'الطالب (خدمة ذاتية عبر التطبيق)',
      changedAt: DateTime(2026, 8, 12, 18, 40),
      revisionNumber: 1,
    ),
    StatusHistoryItemModel(
      id: 'HIST-01',
      fromStatus: 'جديد',
      toStatus: 'مسودة',
      stage: 'المرحلة 1: إنشاء الطلب',
      reason: 'بدء إنشاء طلب التسكين واستيراد البيانات الأكاديمية من سار',
      changedBy: 'الطالب (الرقم الجامعي: 44102938)',
      changedAt: DateTime(2026, 8, 12, 17, 10),
      revisionNumber: 1,
    ),
  ];
}

