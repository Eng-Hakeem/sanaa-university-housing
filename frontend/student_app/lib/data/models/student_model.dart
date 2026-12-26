class StudentModel {
  final String universityId; // الرقم الجامعي من سار
  final String nationalId; // الرقم الوطني
  final String fullName;
  final String gender; // ذكر / أنثى
  final String college; // الكلية (سار)
  final String major; // التخصص (سار)
  final String level; // المستوى الدراسي (سار)
  final String gpa; // المعدل التراكمي (سار)
  final String enrollmentStatus; // حالة القيد (سار: منتظم / مبرز)
  final String governorate; // المحافظة الدائمة
  final String address; // العنوان الدائم
  final String phone;
  final String email;
  final String bloodType;
  final String branchName; // الفرع المسجل به
  final String photoUrl;

  // بيانات خاصة بالطالبات
  final GuardianModel? guardian; // ولي الأمر
  final ProxyModel? proxy; // الوكيل المعتمد
  final List<EmergencyContactModel> emergencyContacts;
  final List<VisitorModel> approvedVisitors;

  StudentModel({
    required this.universityId,
    required this.nationalId,
    required this.fullName,
    required this.gender,
    required this.college,
    required this.major,
    required this.level,
    required this.gpa,
    required this.enrollmentStatus,
    required this.governorate,
    required this.address,
    required this.phone,
    required this.email,
    required this.bloodType,
    required this.branchName,
    this.photoUrl = '',
    this.guardian,
    this.proxy,
    this.emergencyContacts = const [],
    this.approvedVisitors = const [],
  });

  bool get isFemale => gender == 'أنثى' || gender.toLowerCase() == 'female';
}

class GuardianModel {
  final String fullName;
  final String nationalId;
  final String relation; // أب / عم / شقيق
  final String phone;
  final String governorate;
  final String nationalCardImage;

  GuardianModel({
    required this.fullName,
    required this.nationalId,
    required this.relation,
    required this.phone,
    required this.governorate,
    this.nationalCardImage = '',
  });
}

class ProxyModel {
  final String fullName;
  final String nationalId;
  final String phone;
  final String relation;
  final bool isGuardian; // هل الوكيل هو نفسه ولي الأمر
  final bool canPickUp; // صلاحية الاستلام
  final bool canAuthorizeLeave; // صلاحية الإجازات
  final bool isEmergencyContact; // جهة طوارئ

  ProxyModel({
    required this.fullName,
    required this.nationalId,
    required this.phone,
    required this.relation,
    this.isGuardian = false,
    this.canPickUp = true,
    this.canAuthorizeLeave = true,
    this.isEmergencyContact = true,
  });
}

class EmergencyContactModel {
  final String name;
  final String relation;
  final String phone;
  final bool isPrimary;

  EmergencyContactModel({
    required this.name,
    required this.relation,
    required this.phone,
    this.isPrimary = false,
  });
}

class VisitorModel {
  final String name;
  final String relation;
  final String phone;
  final String nationalId;
  final bool isApproved;

  VisitorModel({
    required this.name,
    required this.relation,
    required this.phone,
    required this.nationalId,
    this.isApproved = true,
  });
}
