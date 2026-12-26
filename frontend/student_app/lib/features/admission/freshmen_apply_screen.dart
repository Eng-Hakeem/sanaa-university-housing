import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';

class FreshmenApplyScreen extends StatefulWidget {
  const FreshmenApplyScreen({super.key});

  @override
  State<FreshmenApplyScreen> createState() => _FreshmenApplyScreenState();
}

class _FreshmenApplyScreenState extends State<FreshmenApplyScreen> {
  int _currentStep = 0;
  bool _agreeToTerms = false;
  bool _isSubmitting = false;

  // Controllers for editable fields (initialized from live StudentModel in initState)
  final _phoneController = TextEditingController();
  final _governorateController = TextEditingController();
  final _addressController = TextEditingController();
  final _bloodTypeController = TextEditingController(text: 'O+');
  
  // بيانات ولي الأمر
  final _guardianNameController = TextEditingController();
  final _guardianRelationController = TextEditingController(text: 'أب');
  final _guardianPhoneController = TextEditingController();
  final _guardianIdController = TextEditingController();
  
  // بيانات الوكيل الشرعي
  bool _proxyIsGuardian = true;
  final _proxyNameController = TextEditingController();
  final _proxyRelationController = TextEditingController();
  final _proxyPhoneController = TextEditingController();
  final _proxyIdController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _populateInitialStudentData();
  }

  void _populateInitialStudentData() {
    final st = context.read<AppStateProvider>().currentStudent;
    _phoneController.text = st.phone;
    _governorateController.text = st.governorate.isNotEmpty ? st.governorate : 'تعز';
    _addressController.text = st.address;
    _bloodTypeController.text = st.bloodType.isNotEmpty ? st.bloodType : 'O+';
    if (st.guardian != null) {
      _guardianNameController.text = st.guardian!.fullName;
      _guardianRelationController.text = st.guardian!.relation;
      _guardianPhoneController.text = st.guardian!.phone;
      _guardianIdController.text = st.guardian!.nationalId;
    }
    _proxyIsGuardian = !st.isFemale;
    if (st.proxy != null && !st.proxy!.isGuardian) {
      _proxyIsGuardian = false;
      _proxyNameController.text = st.proxy!.fullName;
      _proxyRelationController.text = st.proxy!.relation;
      _proxyPhoneController.text = st.proxy!.phone;
      _proxyIdController.text = st.proxy!.nationalId;
    }
  }

  bool _validateBeforeNextStep() {
    // القاعدة 5 (الوقاية من الأخطاء مبكراً قبل الانتقال للخطوة التالية)
    if (_currentStep == 1) {
      final phone = _phoneController.text.trim();
      if (phone.length < 9) {
        HciFeedback.error(context, 'يرجى إدخال رقم هاتف صحيح مكون من 9 أرقام على الأقل.');
        return false;
      }
      if (_addressController.text.trim().isEmpty) {
        HciFeedback.error(context, 'يرجى إدخال العنوان الدائم ومحل الإقامة الأصلي.');
        return false;
      }
      if (_guardianNameController.text.trim().isEmpty || _guardianPhoneController.text.trim().isEmpty) {
        HciFeedback.error(context, 'بيانات ولي الأمر (الاسم الرباعي ورقم الهاتف) حقول إلزامية.');
        return false;
      }
    }
    return true;
  }

  // Documents uploaded state
  final Map<String, bool> _uploadedDocs = {
    'national_id': true,
    'uni_card': true,
    'high_school': true,
    'housing_form': true,
    'guardian_id': true,
  };

  @override
  void dispose() {
    _phoneController.dispose();
    _governorateController.dispose();
    _addressController.dispose();
    _bloodTypeController.dispose();
    _guardianNameController.dispose();
    _guardianRelationController.dispose();
    _guardianPhoneController.dispose();
    _guardianIdController.dispose();
    _proxyNameController.dispose();
    _proxyRelationController.dispose();
    _proxyPhoneController.dispose();
    _proxyIdController.dispose();
    super.dispose();
  }

  void _handleSubmitApplication() async {
    if (!_agreeToTerms) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('يرجى الموافقة على الإقرار والتعهد السكني أولاً', style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.crimson,
        ),
      );
      return;
    }

    setState(() => _isSubmitting = true);
    final state = context.read<AppStateProvider>();
    try {
      final res = await state.submitFreshmenApplicationToServer(
        phone: _phoneController.text.trim(),
        governorate: _governorateController.text.trim(),
        address: _addressController.text.trim(),
        bloodType: _bloodTypeController.text.trim(),
        guardianName: _guardianNameController.text.trim(),
        guardianRelation: _guardianRelationController.text.trim(),
        guardianPhone: _guardianPhoneController.text.trim(),
        guardianNationalId: _guardianIdController.text.trim(),
        proxyIsGuardian: _proxyIsGuardian,
        proxyName: _proxyNameController.text.trim(),
        proxyRelation: _proxyRelationController.text.trim(),
        proxyPhone: _proxyPhoneController.text.trim(),
        proxyNationalId: _proxyIdController.text.trim(),
      );
      if (!mounted) return;
      setState(() => _isSubmitting = false);
      final appNum = (res['application_number'] ?? state.application.id).toString();
      final appStatus = (res['status_display'] ?? state.application.status).toString();

      showDialog(
        context: context,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          title: Row(
            children: [
              const Icon(Icons.check_circle, color: AppTheme.success, size: 28),
              const SizedBox(width: 8),
              Text('تم تقديم الطلب بنجاح', style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 16)),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'تم تسجيل طلبك رسمياً في قاعدة البيانات. الحالة الحالية: "$appStatus".',
                style: GoogleFonts.cairo(fontSize: 13),
              ),
              const SizedBox(height: 12),
              HciCopyChip(code: appNum, label: 'رقم الطلب المرجعي'),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () {
                Navigator.pop(ctx);
                Navigator.pop(context);
              },
              child: Text('العودة للرئيسية', style: GoogleFonts.cairo(fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSubmitting = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', ''), style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.crimson,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final student = state.currentStudent;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return PopScope(
      canPop: _currentStep == 0,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        final leave = await HciConfirmDialog.show(
          context,
          title: 'مغادرة نموذج التقديم؟',
          message: 'لديك خطوات قيد التعبئة؛ هل تود مغادرة النموذج أم المتابعة؟',
          confirmLabel: 'مغادرة النموذج',
          cancelLabel: 'متابعة التقديم',
        );
        if (leave && context.mounted) {
          Navigator.of(context).pop();
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text('تقديم طلب تسكين (الخطوة ${_currentStep + 1} من 4)'),
          actions: [
            IconButton(
              tooltip: 'استعادة الحقول للبيانات الأصلية',
              icon: const Icon(Icons.restart_alt),
              onPressed: () {
                setState(() => _populateInitialStudentData());
                HciFeedback.info(context, 'تمت استعادة البيانات الأصلية للحقول ✓');
              },
            ),
          ],
        ),
        body: Column(
        children: [
          // شريط الخطوات المخصص
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurface : Colors.white,
              border: Border(bottom: BorderSide(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder)),
            ),
            child: Row(
              children: [
                _buildStepIndicator(0, 'الأكاديمي والشخصي', _currentStep),
                _buildStepLine(_currentStep > 0),
                _buildStepIndicator(1, student.isFemale ? 'ولي الأمر والوكيل' : 'السكن والتواصل', _currentStep),
                _buildStepLine(_currentStep > 1),
                _buildStepIndicator(2, 'رفع الوثائق', _currentStep),
                _buildStepLine(_currentStep > 2),
                _buildStepIndicator(3, 'الإقرار والإرسال', _currentStep),
              ],
            ),
          ),

          // محتوى الخطوة المحددة
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: _buildCurrentStepContent(student, isDark),
            ),
          ),

          // شريط الأزرار في الأسفل
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurface : Colors.white,
              border: Border(top: BorderSide(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder)),
            ),
            child: Row(
              children: [
                if (_currentStep > 0)
                  Expanded(
                    flex: 1,
                    child: CustomButton(
                      text: 'السابق',
                      isOutlined: true,
                      onPressed: () => setState(() => _currentStep--),
                    ),
                  ),
                if (_currentStep > 0) const SizedBox(width: 12),
                Expanded(
                  flex: 2,
                  child: _currentStep < 3
                      ? CustomButton(
                          text: 'التالي واستمرار',
                          icon: Icons.arrow_back_ios_new,
                          onPressed: () {
                            if (_validateBeforeNextStep()) {
                              setState(() => _currentStep++);
                            }
                          },
                        )
                      : CustomButton(
                          text: 'إرسال الطلب واعتماده',
                          icon: Icons.check,
                          isLoading: _isSubmitting,
                          onPressed: _handleSubmitApplication,
                        ),
                ),
              ],
            ),
          ),
        ],
      ),
      ),
    );
  }

  Widget _buildStepIndicator(int index, String title, int current) {
    final isDone = index < current;
    final isCurrent = index == current;
    final color = isDone ? AppTheme.primaryGreen : (isCurrent ? AppTheme.gold : Colors.grey);

    return Expanded(
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: index <= current ? () => setState(() => _currentStep = index) : null,
        child: Column(
        children: [
          Container(
            width: 28,
            height: 28,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: isDone ? AppTheme.primaryGreen : (isCurrent ? AppTheme.gold : Colors.transparent),
              border: Border.all(color: color, width: 1.5),
            ),
            child: Center(
              child: isDone
                  ? const Icon(Icons.check, size: 16, color: Colors.white)
                  : Text(
                      '${index + 1}',
                      style: GoogleFonts.cairo(
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                        color: isCurrent ? Colors.white : color,
                      ),
                    ),
            ),
          ),
          const SizedBox(height: 4),
          Text(
            title,
            textAlign: TextAlign.center,
            style: GoogleFonts.cairo(
              fontSize: 10,
              fontWeight: isCurrent ? FontWeight.bold : FontWeight.w500,
              color: isCurrent ? AppTheme.gold : (isDone ? AppTheme.primaryGreen : Colors.grey),
            ),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
        ],
        ),
      ),
    );
  }

  Widget _buildStepLine(bool isActive) {
    return Container(
      width: 20,
      height: 2,
      color: isActive ? AppTheme.primaryGreen : Colors.grey.shade300,
      margin: const EdgeInsets.only(bottom: 14),
    );
  }

  Widget _buildCurrentStepContent(dynamic student, bool isDark) {
    switch (_currentStep) {
      case 0:
        return _buildStep1Academic(student, isDark);
      case 1:
        return _buildStep2PersonalAndGuardian(student, isDark);
      case 2:
        return _buildStep3Documents(student, isDark);
      case 3:
        return _buildStep4Review(student, isDark);
      default:
        return const SizedBox();
    }
  }

  // 1. البيانات الأكاديمية المستوردة من سار للقراءة فقط
  Widget _buildStep1Academic(dynamic student, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: AppTheme.infoBlue.withOpacity(0.08),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppTheme.infoBlue.withOpacity(0.3)),
          ),
          child: Row(
            children: [
              const Icon(Icons.sync, color: AppTheme.infoBlue, size: 22),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'تم جلب البيانات الأكاديمية أدناه مباشرة وبشكل رسمي من نظام سار المركزي (SAR) وهي للقراءة فقط.',
                  style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 18),
        CustomTextField(
          label: 'الاسم الرباعي واللقب',
          initialValue: student.fullName,
          readOnly: true,
          prefixIcon: Icons.person,
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: CustomTextField(
                label: 'الرقم الجامعي',
                initialValue: student.universityId,
                readOnly: true,
                prefixIcon: Icons.badge,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: CustomTextField(
                label: 'الرقم الوطني',
                initialValue: student.nationalId,
                readOnly: true,
                prefixIcon: Icons.credit_card,
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        CustomTextField(
          label: 'الكلية',
          initialValue: student.college,
          readOnly: true,
          prefixIcon: Icons.school,
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: CustomTextField(
                label: 'التخصص',
                initialValue: student.major,
                readOnly: true,
                prefixIcon: Icons.computer,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: CustomTextField(
                label: 'المعدل / التقدير',
                initialValue: student.gpa,
                readOnly: true,
                prefixIcon: Icons.star,
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        CustomTextField(
          label: 'فرع السكن المخصص آلياً حسب الجنس',
          initialValue: student.branchName,
          readOnly: true,
          prefixIcon: Icons.location_on,
        ),
      ],
    );
  }

  // 2. البيانات السكنية وبيانات الطالبات وأولياء الأمور
  Widget _buildStep2PersonalAndGuardian(dynamic student, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'البيانات السكنية ووسائل التواصل',
          style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: CustomTextField(
                label: 'رقم الهاتف الشخصي',
                controller: _phoneController,
                prefixIcon: Icons.phone,
                keyboardType: TextInputType.phone,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: CustomTextField(
                label: 'فصيلة الدم',
                controller: _bloodTypeController,
                prefixIcon: Icons.bloodtype,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        // القاعدة 8: الاختيار بالتعرّف بدلاً من التذكر لفصيلة الدم
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: ['O+', 'O-', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-'].map((bt) {
            final selected = _bloodTypeController.text.trim().toUpperCase() == bt;
            return ChoiceChip(
              label: Text(bt, style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold)),
              selected: selected,
              selectedColor: AppTheme.primaryGreen.withValues(alpha: 0.18),
              onSelected: (_) => setState(() => _bloodTypeController.text = bt),
              visualDensity: VisualDensity.compact,
            );
          }).toList(),
        ),
        const SizedBox(height: 14),
        CustomTextField(
          label: 'العنوان الدائم ومحل الإقامة الأصلي',
          controller: _addressController,
          prefixIcon: Icons.home,
        ),
        const SizedBox(height: 24),

        // ================= قسم بيانات ولي الأمر (إلزامي لكلا الطالب والطالبة) =================
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: AppTheme.primaryGreen.withOpacity(isDark ? 0.1 : 0.05),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3), width: 1.2),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.family_restroom, color: AppTheme.primaryGreen, size: 22),
                      const SizedBox(width: 8),
                      Text(
                        'بيانات ولي الأمر',
                        style: GoogleFonts.cairo(
                          fontSize: 14,
                          fontWeight: FontWeight.bold,
                          color: isDark ? AppTheme.darkTextPrimary : AppTheme.primaryGreen,
                        ),
                      ),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                    decoration: BoxDecoration(
                      color: AppTheme.crimson.withOpacity(0.12),
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(color: AppTheme.crimson.withOpacity(0.4)),
                    ),
                    child: Text(
                      'إجباري للطلاب والطالبات',
                      style: GoogleFonts.cairo(fontSize: 10, fontWeight: FontWeight.bold, color: AppTheme.crimson),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'المرجع الرسمي للتواصل في حالات الطوارئ والإشعارات الإدارية والتنظيمية.',
                style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
              ),
              const SizedBox(height: 14),
              CustomTextField(
                label: 'اسم ولي الأمر الرباعي *',
                controller: _guardianNameController,
                prefixIcon: Icons.person,
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: CustomTextField(
                      label: 'صلة القرابة *',
                      controller: _guardianRelationController,
                      prefixIcon: Icons.people_alt,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: CustomTextField(
                      label: 'رقم هاتف ولي الأمر *',
                      controller: _guardianPhoneController,
                      prefixIcon: Icons.phone,
                      keyboardType: TextInputType.phone,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              CustomTextField(
                label: 'رقم بطاقة ولي الأمر الوطنية',
                controller: _guardianIdController,
                prefixIcon: Icons.credit_card,
              ),
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton.icon(
                  icon: const Icon(Icons.person_add_alt_1, size: 18),
                  label: Text('تأكيد واعتماد ولي الأمر', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppTheme.primaryGreen,
                    side: const BorderSide(color: AppTheme.primaryGreen),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: () {
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(
                        content: Text('تم اعتماد بيانات ولي الأمر بنجاح', style: GoogleFonts.cairo()),
                        backgroundColor: AppTheme.success,
                        duration: const Duration(seconds: 1),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 18),

        // ================= قسم بيانات الوكيل الشرعي (إجباري للطالبة / اختياري للطالب) =================
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: student.isFemale
                ? Colors.pink.shade50.withOpacity(isDark ? 0.1 : 0.8)
                : AppTheme.infoBlue.withOpacity(isDark ? 0.1 : 0.05),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: student.isFemale ? Colors.pink.shade300 : AppTheme.infoBlue.withOpacity(0.3),
              width: 1.2,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Icon(
                        Icons.shield,
                        color: student.isFemale ? Colors.pink.shade700 : AppTheme.infoBlue,
                        size: 22,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'بيانات الوكيل الشرعي',
                        style: GoogleFonts.cairo(
                          fontSize: 14,
                          fontWeight: FontWeight.bold,
                          color: student.isFemale
                              ? (isDark ? Colors.pink.shade200 : Colors.pink.shade900)
                              : (isDark ? AppTheme.darkTextPrimary : AppTheme.infoBlue),
                        ),
                      ),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                    decoration: BoxDecoration(
                      color: student.isFemale
                          ? Colors.pink.shade100
                          : Colors.grey.shade200,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      student.isFemale ? 'إجباري للطالبات' : 'اختياري للطلاب',
                      style: GoogleFonts.cairo(
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                        color: student.isFemale ? Colors.pink.shade900 : Colors.black87,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),

              // خيار الوكيل هو ولي الأمر
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                decoration: BoxDecoration(
                  color: isDark ? Colors.black26 : Colors.white,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.grey.shade300),
                ),
                child: Row(
                  children: [
                    Checkbox(
                      value: _proxyIsGuardian,
                      activeColor: AppTheme.primaryGreen,
                      onChanged: (val) {
                        setState(() {
                          _proxyIsGuardian = val ?? false;
                          if (_proxyIsGuardian) {
                            _proxyNameController.text = _guardianNameController.text;
                            _proxyRelationController.text = _guardianRelationController.text;
                            _proxyPhoneController.text = _guardianPhoneController.text;
                            _proxyIdController.text = _guardianIdController.text;
                          }
                        });
                      },
                    ),
                    Expanded(
                      child: Text(
                        'الوكيل الشرعي هو نفسه ولي الأمر',
                        style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),

              if (_proxyIsGuardian) ...[
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.success.withOpacity(0.08),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.check_circle, color: AppTheme.success, size: 18),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'تم اعتماد ولي الأمر (${_guardianNameController.text}) كوكيل شرعي معتمد تلقائياً.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.success, fontWeight: FontWeight.w600),
                        ),
                      ),
                    ],
                  ),
                ),
              ] else ...[
                CustomTextField(
                  label: 'اسم الوكيل الشرعي الرباعي *',
                  controller: _proxyNameController,
                  prefixIcon: Icons.person_pin,
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: CustomTextField(
                        label: 'صلة قرابة الوكيل *',
                        controller: _proxyRelationController,
                        prefixIcon: Icons.link,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: CustomTextField(
                        label: 'هاتف الوكيل *',
                        controller: _proxyPhoneController,
                        prefixIcon: Icons.phone,
                        keyboardType: TextInputType.phone,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                CustomTextField(
                  label: 'رقم بطاقة الوكيل',
                  controller: _proxyIdController,
                  prefixIcon: Icons.credit_card,
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  // 3. رفع وتصحيح الوثائق
  Widget _buildStep3Documents(dynamic student, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'رفع وتدقيق الوثائق الإلزامية',
          style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 6),
        Text(
          'يرجى التأكد من رفع صور واضحة للوثائق الرسمية المطلوبة لاستكمال التقديم.',
          style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
        ),
        const SizedBox(height: 16),
        ListView.separated(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          itemCount: AppConstants.requiredDocuments.length,
          separatorBuilder: (ctx, i) => const SizedBox(height: 10),
          itemBuilder: (ctx, i) {
            final doc = AppConstants.requiredDocuments[i];
            final isUploaded = _uploadedDocs[doc['id']] ?? false;

            return GlassCard(
              padding: const EdgeInsets.all(14),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: isUploaded ? AppTheme.success.withOpacity(0.12) : Colors.grey.withOpacity(0.1),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      isUploaded ? Icons.check_circle : Icons.upload_file,
                      color: isUploaded ? AppTheme.success : Colors.grey,
                      size: 22,
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          doc['title']!,
                          style: GoogleFonts.cairo(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                          ),
                        ),
                        Text(
                          isUploaded ? 'تم الرفع وجاهز للتدقيق (PDF/صورة)' : 'مطلوب الرفع (${doc['type']})',
                          style: GoogleFonts.cairo(
                            fontSize: 11,
                            color: isUploaded ? AppTheme.success : AppTheme.lightTextSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: isUploaded ? Colors.grey.shade200 : AppTheme.primaryGreen,
                      foregroundColor: isUploaded ? Colors.black87 : Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      minimumSize: Size.zero,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onPressed: () {
                      setState(() {
                        _uploadedDocs[doc['id']!] = true;
                      });
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text('تم رفع وتحديث: ${doc['title']}', style: GoogleFonts.cairo()),
                          backgroundColor: AppTheme.success,
                          duration: const Duration(seconds: 1),
                        ),
                      );
                    },
                    child: Text(
                      isUploaded ? 'استبدال' : 'رفع الملف',
                      style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
            );
          },
        ),
      ],
    );
  }

  // 4. مراجعة الطلب والإقرار النهائي
  Widget _buildStep4Review(dynamic student, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'مراجعة ملخص الطلب والإقرار',
          style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 14),
        GlassCard(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              _buildSummaryRow('اسم الطالب:', student.fullName),
              _buildSummaryRow('الرقم الجامعي:', student.universityId),
              _buildSummaryRow('الكلية والتخصص:', '${student.college} - ${student.major}'),
              _buildSummaryRow('الفرع السكني:', student.branchName),
              _buildSummaryRow('الهاتف والعنوان:', '${_phoneController.text} - ${_addressController.text}'),
              _buildSummaryRow('ولي الأمر:', '${_guardianNameController.text} (${_guardianRelationController.text}) - ${_guardianPhoneController.text}'),
              _buildSummaryRow('الوكيل الشرعي:', _proxyIsGuardian ? 'نفس ولي الأمر (${_guardianNameController.text})' : '${_proxyNameController.text} (${_proxyRelationController.text}) - ${_proxyPhoneController.text}'),
              _buildSummaryRow('الوثائق المرفوعة:', '4 وثائق رسمية معتمدة'),
            ],
          ),
        ),
        const SizedBox(height: 20),

        // التعهد والإقرار
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: AppTheme.gold.withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppTheme.gold.withOpacity(0.4)),
          ),
          child: Column(
            children: [
              Row(
                children: [
                  const Icon(Icons.gavel, color: AppTheme.goldDark, size: 20),
                  const SizedBox(width: 8),
                  Text(
                    'التعهد والالتزام باللائحة السكنية',
                    style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'أقر بصحة كافة البيانات والوثائق المرفوعة، وأتعهد بالالتزام بأنظمة ولوائح السكن الجامعي لجامعة صنعاء، وأعلم بأن القبول بعد المفاضلة مشروط باجتياز الفحص الطبي والموافقة الأمنية وسداد الرسوم عبر سار.',
                style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Checkbox(
                    value: _agreeToTerms,
                    activeColor: AppTheme.primaryGreen,
                    onChanged: (val) => setState(() => _agreeToTerms = val ?? false),
                  ),
                  Expanded(
                    child: Text(
                      'أوافق على الشروط والتعهد أعلاه وقفل الطلب',
                      style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildSummaryRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 110,
            child: Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary, fontWeight: FontWeight.w600)),
          ),
          Expanded(
            child: Text(value, style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }
}
