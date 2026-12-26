class HousingApplicationModel {
  final String id;
  final String studentId;
  final String academicYear;
  final String applicationType; // مستجد / تجديد قدامى / استضافة
  final String status; // مسودة / قيد المراجعة / مقبول مبدئياً / فحص طبي / موافقة أمنية / بانتظار السداد / مقبول نهائياً / مسكن
  final int currentStep; // 1 to 8
  final DateTime submissionDate;
  final double score; // درجة المفاضلة المحتسبة
  final Map<String, double> scoreBreakdown; // تفصيل معايير المفاضلة
  final List<DocumentItemModel> documents;
  
  // الفحص الطبي
  final MedicalCheckModel? medicalCheck;
  // الموافقة الأمنية
  final SecurityCheckModel? securityCheck;
  // الحافظة المالية
  final HafithaModel? hafitha;
  // التسكين النهائي
  final AllocatedBedModel? allocatedBed;

  HousingApplicationModel({
    required this.id,
    required this.studentId,
    required this.academicYear,
    required this.applicationType,
    required this.status,
    required this.currentStep,
    required this.submissionDate,
    this.score = 0.0,
    this.scoreBreakdown = const {},
    this.documents = const [],
    this.medicalCheck,
    this.securityCheck,
    this.hafitha,
    this.allocatedBed,
  });
}

class DocumentItemModel {
  final String id;
  final String title;
  final String type;
  final String fileUrl;
  final String status; // معتمد / قيد المراجعة / مرفوض بحاجة استبدال
  final String? rejectReason;
  final int version;
  final DateTime uploadedAt;

  DocumentItemModel({
    required this.id,
    required this.title,
    required this.type,
    required this.fileUrl,
    required this.status,
    this.rejectReason,
    this.version = 1,
    required this.uploadedAt,
  });
}

class MedicalCheckModel {
  final String status; // لائق / غير لائق / يحتاج مراجعة / لائق بشروط
  final String hospitalName;
  final DateTime checkDate;
  final String doctorNotes; // ملاحظات إجرائية عامة دون تفاصيل تشخيصية حساسة
  final bool hasGrievance;

  MedicalCheckModel({
    required this.status,
    this.hospitalName = 'مستشفى جامعة صنعاء',
    required this.checkDate,
    this.doctorNotes = 'تم إجراء الفحص السريري والمخبري واجتياز المعايير السكنية',
    this.hasGrievance = false,
  });
}

class SecurityCheckModel {
  final String status; // موافقة / قيد المراجعة / بحاجة استكمال / مرفوض
  final String reviewerName; // موظف الحرس الجامعي
  final DateTime reviewDate;
  final String notes;
  final bool hasGrievance;

  SecurityCheckModel({
    required this.status,
    required this.reviewerName,
    required this.reviewDate,
    this.notes = 'تم استكمال المراجعة الأمنية والاعتماد',
    this.hasGrievance = false,
  });
}

class HafithaModel {
  final int? id;
  final String hafithaNumber;
  final double amount;
  final String academicYear;
  final DateTime issueDate;
  final DateTime expiryDate;
  final String status; // بانتظار السداد / مسددة رسمياً / منتهية الصلاحية
  final String paymentChannel;
  final DateTime? paymentConfirmedDate;
  final String saarTransactionRef;
  final bool hasExceptionReceipt;
  final String exceptionReceiptNotes;

  HafithaModel({
    this.id,
    required this.hafithaNumber,
    required this.amount,
    required this.academicYear,
    required this.issueDate,
    required this.expiryDate,
    required this.status,
    this.paymentChannel = '',
    this.paymentConfirmedDate,
    this.saarTransactionRef = '',
    this.hasExceptionReceipt = false,
    this.exceptionReceiptNotes = '',
  });

  bool get isPaid =>
      status == 'PAID' ||
      status == 'مسددة' ||
      status == 'مسددة رسمياً' ||
      status.contains('مسددة');
}

class AllocatedBedModel {
  final String buildingName;
  final String floorNumber;
  final String roomNumber;
  final String bedNumber;
  final DateTime allocatedDate;
  final String approvedBy; // وحدة نظم المعلومات

  AllocatedBedModel({
    required this.buildingName,
    required this.floorNumber,
    required this.roomNumber,
    required this.bedNumber,
    required this.allocatedDate,
    this.approvedBy = 'وحدة نظم المعلومات - إدارة الإسكان',
  });
}
