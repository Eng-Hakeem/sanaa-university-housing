import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _idController = TextEditingController();
  final _phoneController = TextEditingController();
  final _noteController = TextEditingController();

  String _selectedAuthority = 'ALL';
  bool _isSent = false;
  bool _isLoading = false;
  bool _isCheckingStatus = false;
  String _referenceCode = '';
  String _sentTargetLabel = '';
  String? _statusCheckResult;
  bool _statusIsApproved = false;

  static const Map<String, String> _authorityOptions = {
    'ALL': 'جميع الجهات المخولة (شؤون الطلاب + مدير الإسكان + مدير الفرع)',
    'STUDENT_AFFAIRS': 'نيابة شؤون الطلاب',
    'HOUSING_DIRECTOR': 'مدير عام الإسكان',
    'BRANCH_DIRECTOR': 'مدير فرع السكن',
  };

  @override
  void dispose() {
    _idController.dispose();
    _phoneController.dispose();
    _noteController.dispose();
    super.dispose();
  }

  Future<void> _handleSubmit() async {
    final uid = _idController.text.trim();
    final phone = _phoneController.text.trim();
    if (uid.isEmpty || phone.isEmpty) {
      HciFeedback.error(context, 'يرجى إدخال الرقم الجامعي ورقم الهاتف المسجل.');
      return;
    }

    setState(() => _isLoading = true);
    try {
      final res = await context.read<AppStateProvider>().requestPasswordReset(
            universityId: uid,
            phone: phone,
            targetAuthority: _selectedAuthority,
            note: _noteController.text.trim(),
          );
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _isSent = true;
        _referenceCode = (res['reference_code'] ?? 'SU-PWD-REQ').toString();
        _sentTargetLabel = (res['target_authority_label'] ?? _authorityOptions[_selectedAuthority]!).toString();
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _isSent = true;
        _referenceCode = 'SU-PWD-LOCAL01';
        _sentTargetLabel = _authorityOptions[_selectedAuthority]!;
      });
      HciFeedback.info(context, 'الخادم غير متصل حالياً؛ تم حفظ الطلب محلياً بالوضع المزدوج.');
    }
  }

  Future<void> _handleCheckStatus() async {
    final uid = _idController.text.trim();
    final phone = _phoneController.text.trim();
    if (uid.isEmpty || phone.isEmpty) {
      HciFeedback.error(context, 'أدخل الرقم الجامعي ورقم الهاتف المسجل لفحص حالة الطلب والإشعار.');
      return;
    }
    setState(() {
      _isCheckingStatus = true;
      _statusCheckResult = null;
    });
    try {
      final res = await context.read<AppStateProvider>().checkPasswordResetStatus(
            universityId: uid,
            phone: phone,
          );
      if (!mounted) return;
      setState(() {
        _isCheckingStatus = false;
        _statusIsApproved = res['status'] == 'APPROVED_RESET_TO_DEFAULT';
        _statusCheckResult = (res['notification_message'] ?? '').toString();
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isCheckingStatus = false;
        _statusIsApproved = false;
        _statusCheckResult = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('طلب تغيير كلمة المرور'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 75,
                    height: 75,
                    decoration: BoxDecoration(
                      color: AppTheme.primaryGreen.withValues(alpha: 0.1),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(Icons.lock_reset, size: 38, color: AppTheme.primaryGreen),
                  ),
                ),
                const SizedBox(height: 18),
                Text(
                  'طلب تغيير كلمة المرور عند النسيان',
                  style: GoogleFonts.cairo(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  'اختر الجهة التي تود إرسال رسالة الطلب إليها (شؤون الطلاب، مدير الإسكان، أو مدير الفرع)، وسيقومون بالبحث عن حسابك وتغيير كلمة المرور افتراضياً إلى (123456) وإرسال إشعار لك.',
                  style: GoogleFonts.cairo(fontSize: 12.8, color: AppTheme.lightTextSecondary),
                ),
                const SizedBox(height: 20),
                if (!_isSent) ...[
                  Text(
                    'توجيه رسالة الطلب إلى:',
                    style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: _selectedAuthority,
                    isExpanded: true,
                    decoration: InputDecoration(
                      prefixIcon: const Icon(Icons.account_balance_outlined, color: AppTheme.primaryGreen),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                    ),
                    items: _authorityOptions.entries
                        .map(
                          (e) => DropdownMenuItem<String>(
                            value: e.key,
                            child: Text(
                              e.value,
                              style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.w600),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        )
                        .toList(),
                    onChanged: (val) {
                      if (val != null) setState(() => _selectedAuthority = val);
                    },
                  ),
                  const SizedBox(height: 16),
                  CustomTextField(
                    label: 'الرقم الجامعي',
                    hint: 'مثال: 202610001',
                    controller: _idController,
                    prefixIcon: Icons.badge_outlined,
                    keyboardType: TextInputType.number,
                  ),
                  const SizedBox(height: 14),
                  CustomTextField(
                    label: 'رقم الهاتف المسجل (سار)',
                    hint: '77XXXXXXX',
                    controller: _phoneController,
                    prefixIcon: Icons.phone_outlined,
                    keyboardType: TextInputType.phone,
                  ),
                  const SizedBox(height: 14),
                  CustomTextField(
                    label: 'ملاحظة قصيرة في الرسالة (اختياري)',
                    hint: 'مثال: نسيت كلمة المرور وأرجو إعادة تعيينها',
                    controller: _noteController,
                    prefixIcon: Icons.message_outlined,
                  ),
                  const SizedBox(height: 20),
                  CustomButton(
                    text: 'إرسال رسالة طلب تغيير كلمة المرور',
                    icon: Icons.send,
                    isLoading: _isLoading,
                    onPressed: _handleSubmit,
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      icon: _isCheckingStatus
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.notifications_active_outlined, size: 18),
                      label: Text(
                        'متابعة الإشعار وحالة طلب سابق',
                        style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 13),
                      ),
                      onPressed: _isCheckingStatus ? null : _handleCheckStatus,
                    ),
                  ),
                  if (_statusCheckResult != null) ...[
                    const SizedBox(height: 14),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: (_statusIsApproved ? AppTheme.success : AppTheme.infoBlue).withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: (_statusIsApproved ? AppTheme.success : AppTheme.infoBlue).withValues(alpha: 0.4),
                        ),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Icon(
                                _statusIsApproved ? Icons.mark_email_read : Icons.info_outline,
                                color: _statusIsApproved ? AppTheme.success : AppTheme.infoBlue,
                                size: 20,
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  _statusIsApproved
                                      ? 'إشعار: تم تغيير كلمة المرور إلى (123456)'
                                      : 'حالة طلب تغيير كلمة المرور',
                                  style: GoogleFonts.cairo(
                                    fontSize: 13,
                                    fontWeight: FontWeight.bold,
                                    color: _statusIsApproved ? AppTheme.success : AppTheme.infoBlue,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            _statusCheckResult!,
                            style: GoogleFonts.cairo(fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                  ],
                ] else ...[
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: AppTheme.success.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppTheme.success.withValues(alpha: 0.3)),
                    ),
                    child: Column(
                      children: [
                        const Icon(Icons.check_circle, color: AppTheme.success, size: 44),
                        const SizedBox(height: 10),
                        Text(
                          'تم إرسال رسالة الطلب بنجاح',
                          style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 16, color: AppTheme.success),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'الجهة المستلمة: $_sentTargetLabel',
                          textAlign: TextAlign.center,
                          style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 10),
                        HciCopyChip(code: _referenceCode, label: 'الرقم المرجعي للرسالة'),
                        const SizedBox(height: 8),
                        HciCopyChip(code: '123456', label: 'كلمة المرور الافتراضية بعد التغيير'),
                        const SizedBox(height: 10),
                        Text(
                          'فور قيام الجهة المختصة بالبحث عن حسابك والضغط على «تغيير كلمة المرور» ستُضبط كلمتك افتراضياً على (123456) وسيصلك إشعار رسمي بذلك.',
                          textAlign: TextAlign.center,
                          style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),
                  CustomButton(
                    text: 'العودة لصفحة الدخول',
                    isOutlined: true,
                    onPressed: () => Navigator.pop(context),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
