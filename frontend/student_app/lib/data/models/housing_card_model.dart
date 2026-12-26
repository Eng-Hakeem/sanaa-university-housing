class HousingCardModel {
  final String cardNumber;
  final String studentName;
  final String universityId;
  final String nationalId;
  final String college;
  final String major;
  final String level; // المستوى الدراسي
  final String housingNumber; // رقم التسكين
  final String hijriIssueDate; // تاريخ الإصدار الهجري
  final String gregorianIssueDate; // الموافق ميلادي
  final String directorName; // اسم مدير الإسكان
  final String branchName;
  final String buildingName;
  final String roomNumber;
  final String bedNumber;
  final String academicYear;
  final DateTime issueDate;
  final DateTime expiryDate;
  final String cardStatus; // نشطة / ملغية / بدل فاقد
  final String qrCodePayload;
  final String barcode;
  final String cardTheme; // CLASSIC_GREEN, ROYAL_NAVY, etc.

  HousingCardModel({
    required this.cardNumber,
    required this.studentName,
    required this.universityId,
    required this.nationalId,
    required this.college,
    required this.major,
    this.level = 'الرابع',
    this.housingNumber = 'HOU-2026-0089',
    this.hijriIssueDate = '15 صفر 1448هـ',
    this.gregorianIssueDate = '27 أغسطس 2026م',
    this.directorName = 'أ.د. محمد الشميري',
    required this.branchName,
    required this.buildingName,
    required this.roomNumber,
    required this.bedNumber,
    required this.academicYear,
    required this.issueDate,
    required this.expiryDate,
    required this.cardStatus,
    required this.qrCodePayload,
    required this.barcode,
    this.cardTheme = 'CLASSIC_GREEN',
  });

  HousingCardModel copyWith({
    String? cardNumber,
    String? studentName,
    String? universityId,
    String? nationalId,
    String? college,
    String? major,
    String? level,
    String? housingNumber,
    String? hijriIssueDate,
    String? gregorianIssueDate,
    String? directorName,
    String? branchName,
    String? buildingName,
    String? roomNumber,
    String? bedNumber,
    String? academicYear,
    DateTime? issueDate,
    DateTime? expiryDate,
    String? cardStatus,
    String? qrCodePayload,
    String? barcode,
    String? cardTheme,
  }) {
    return HousingCardModel(
      cardNumber: cardNumber ?? this.cardNumber,
      studentName: studentName ?? this.studentName,
      universityId: universityId ?? this.universityId,
      nationalId: nationalId ?? this.nationalId,
      college: college ?? this.college,
      major: major ?? this.major,
      level: level ?? this.level,
      housingNumber: housingNumber ?? this.housingNumber,
      hijriIssueDate: hijriIssueDate ?? this.hijriIssueDate,
      gregorianIssueDate: gregorianIssueDate ?? this.gregorianIssueDate,
      directorName: directorName ?? this.directorName,
      branchName: branchName ?? this.branchName,
      buildingName: buildingName ?? this.buildingName,
      roomNumber: roomNumber ?? this.roomNumber,
      bedNumber: bedNumber ?? this.bedNumber,
      academicYear: academicYear ?? this.academicYear,
      issueDate: issueDate ?? this.issueDate,
      expiryDate: expiryDate ?? this.expiryDate,
      cardStatus: cardStatus ?? this.cardStatus,
      qrCodePayload: qrCodePayload ?? this.qrCodePayload,
      barcode: barcode ?? this.barcode,
      cardTheme: cardTheme ?? this.cardTheme,
    );
  }
}
