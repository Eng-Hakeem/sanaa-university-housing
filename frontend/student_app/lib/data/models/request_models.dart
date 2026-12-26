class LeaveRequestModel {
  final String id;
  final int? rawId;
  final String leaveType;
  final DateTime startDate;
  final DateTime endDate;
  final String reason;
  final String destinationAddress;
  final String status; // معتمد / قيد المراجعة / مرفوض / ملغاة
  final String statusCode; // PENDING / APPROVED / REJECTED / CANCELLED
  final String? rejectReason;
  final DateTime submittedAt;
  final String? approvedBy; // مدير الفرع

  LeaveRequestModel({
    required this.id,
    this.rawId,
    required this.leaveType,
    required this.startDate,
    required this.endDate,
    required this.reason,
    required this.destinationAddress,
    required this.status,
    this.statusCode = '',
    this.rejectReason,
    required this.submittedAt,
    this.approvedBy,
  });

  bool get isPending => statusCode == 'PENDING' || status.contains('قيد');

  int get totalDays => endDate.difference(startDate).inDays + 1;
}

class LatePermitModel {
  final String id;
  final DateTime expectedDate;
  final String expectedTime; // e.g. "10:30 م"
  final String reason;
  final String status; // معتمد / قيد المراجعة / مرفوض
  final String? qrCode;
  final DateTime submittedAt;

  LatePermitModel({
    required this.id,
    required this.expectedDate,
    required this.expectedTime,
    required this.reason,
    required this.status,
    this.qrCode,
    required this.submittedAt,
  });
}

class TransferRequestModel {
  final String id;
  final String requestType; // نقل غرفة / إخلاء طرف
  final String currentBuilding;
  final String currentRoom;
  final String targetBuilding;
  final String targetRoomPreference;
  final String reason;
  final String status; // معتمد / قيد المراجعة / مرفوض
  final DateTime submittedAt;
  final bool inventoryCheckPassed; // فحص العهد مع مشرف المبنى

  TransferRequestModel({
    required this.id,
    required this.requestType,
    required this.currentBuilding,
    required this.currentRoom,
    required this.targetBuilding,
    required this.targetRoomPreference,
    required this.reason,
    required this.status,
    required this.submittedAt,
    this.inventoryCheckPassed = false,
  });
}

class AttendanceRecordModel {
  final DateTime date;
  final String status; // حاضر / غائب / في إجازة معتمدة
  final String shift; // الوردية المسائية
  final String supervisorName;
  final String? notes;

  AttendanceRecordModel({
    required this.date,
    required this.status,
    this.shift = 'الوردية المسائية (09:00 م)',
    required this.supervisorName,
    this.notes,
  });
}

class CustodyItemModel {
  final String id;
  final String itemName;
  final String itemCode;
  final String condition; // ممتاز / جيد / تالف جزئياً
  final DateTime assignedDate;
  final String buildingSupervisor;

  CustodyItemModel({
    required this.id,
    required this.itemName,
    required this.itemCode,
    required this.condition,
    required this.assignedDate,
    required this.buildingSupervisor,
  });
}

class ViolationModel {
  final String id;
  final String violationType;
  final String description;
  final double fineAmount;
  final String settlementStatus; // غير مسواة / مسواة إدارياً / ملغاة
  final DateTime date;
  final String settledBy;

  ViolationModel({
    required this.id,
    required this.violationType,
    required this.description,
    required this.fineAmount,
    required this.settlementStatus,
    required this.date,
    this.settledBy = '',
  });

  bool get isSettled => settlementStatus == 'مسواة إدارياً';
}

class AppealModel {
  final String id;
  final String appealType; // طبي / أمني / مفاضلة / مخالفة
  final String targetDecision;
  final String reason;
  final String status; // قيد المراجعة / مقبول / مرفوض / معادة للجهة
  final String? decisionReason;
  final String? decidedBy; // مسؤول النظام/نيابة شؤون الطلاب
  final DateTime submittedAt;
  final DateTime? decidedAt;
  final List<String> attachments;

  AppealModel({
    required this.id,
    required this.appealType,
    required this.targetDecision,
    required this.reason,
    required this.status,
    this.decisionReason,
    this.decidedBy,
    required this.submittedAt,
    this.decidedAt,
    this.attachments = const [],
  });

  bool get isPending => status == 'قيد المراجعة' || status.contains('مراجعة');
  bool get isAccepted => status == 'مقبول' || status.contains('قبول');
}

class PersonalItemModel {
  final String id;
  final String itemName;
  final String itemCategory; // لابتوب / أجهزة كهربائية / دراجة / شخصي
  final String serialNumber;
  final String condition; // ممتاز / جيد / مستعمل
  final DateTime registeredAt;
  final String notes;

  PersonalItemModel({
    required this.id,
    required this.itemName,
    required this.itemCategory,
    required this.serialNumber,
    required this.condition,
    required this.registeredAt,
    this.notes = '',
  });
}

class CheckinRecordModel {
  final String id;
  final DateTime checkinDate;
  final bool keyReceived;
  final bool roomInspected;
  final bool custodyConfirmed;
  final String processedBy; // مشرف المبنى
  final String notes;

  CheckinRecordModel({
    required this.id,
    required this.checkinDate,
    required this.keyReceived,
    required this.roomInspected,
    required this.custodyConfirmed,
    this.processedBy = 'مشرف المبنى المعتمد',
    this.notes = 'تم استلام المفتاح وفحص محتويات الغرفة بنجاح',
  });
}

class GuardianSummonsModel {
  final String id;
  final String summonsFor; // ولي الأمر / الوكيل الشرعي
  final String contactPersonName;
  final String contactPhone;
  final String reason;
  final DateTime appointmentDate;
  final String appointmentTime;
  final String status; // بانتظار الحضور / تم الحضور والمقابلة / مغلق
  final String? outcomeNotes;
  final String issuedBy;
  final DateTime issuedAt;

  GuardianSummonsModel({
    required this.id,
    required this.summonsFor,
    required this.contactPersonName,
    required this.contactPhone,
    required this.reason,
    required this.appointmentDate,
    required this.appointmentTime,
    required this.status,
    this.outcomeNotes,
    this.issuedBy = 'نيابة شؤون الطلاب - إدارة السكن',
    required this.issuedAt,
  });
}

class NotificationItemModel {
  final String id;
  final String title;
  final String content;
  final String category; // إداري / مالي / أمني / صحي / أكاديمي
  final bool isRead;
  final DateTime createdAt;
  final String? targetScreen; // اسم الشاشة للانتقال السريع
  final String? actionLabel;

  NotificationItemModel({
    required this.id,
    required this.title,
    required this.content,
    required this.category,
    this.isRead = false,
    required this.createdAt,
    this.targetScreen,
    this.actionLabel,
  });

  NotificationItemModel copyWith({bool? isRead}) {
    return NotificationItemModel(
      id: id,
      title: title,
      content: content,
      category: category,
      isRead: isRead ?? this.isRead,
      createdAt: createdAt,
      targetScreen: targetScreen,
      actionLabel: actionLabel,
    );
  }
}

class OfficialCertificateModel {
  final String id;
  final String title;
  final String documentType; // إفادة سكن / إخلاء طرف / تعهد ولائحة
  final String certificateNumber;
  final String verificationCode;
  final String academicYear;
  final DateTime issueDate;
  final String hijriDate;
  final String issuedBy;
  final String qrPayload;
  final String status; // سارية ومعتمدة / منتهية / ملغاة

  OfficialCertificateModel({
    required this.id,
    required this.title,
    required this.documentType,
    required this.certificateNumber,
    required this.verificationCode,
    required this.academicYear,
    required this.issueDate,
    required this.hijriDate,
    this.issuedBy = 'نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي',
    required this.qrPayload,
    this.status = 'سارية ومعتمدة رسمياً',
  });
}

class StatusHistoryItemModel {
  final String id;
  final String fromStatus;
  final String toStatus;
  final String stage;
  final String reason;
  final String changedBy;
  final DateTime changedAt;
  final int revisionNumber;

  StatusHistoryItemModel({
    required this.id,
    required this.fromStatus,
    required this.toStatus,
    required this.stage,
    required this.reason,
    required this.changedBy,
    required this.changedAt,
    this.revisionNumber = 1,
  });
}

