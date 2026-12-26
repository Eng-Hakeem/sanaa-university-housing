import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';
import '../clearance/hafitha_payment_screen.dart';
import '../operations/transfer_eviction_screen.dart';

class RenewalScreen extends StatefulWidget {
  const RenewalScreen({super.key});

  @override
  State<RenewalScreen> createState() => _RenewalScreenState();
}

class _RenewalScreenState extends State<RenewalScreen> {
  int _selectedRenewalOption = 0; // 0: البقاء بنفس الغرفة، 1: طلب نقل، 2: إخلاء طرف
  bool _isLoading = false;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final student = state.currentStudent;
    final card = state.housingCard;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('تجديد تسكين الطلاب القدامى'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // بطاقة توجيهية عن مسار القدامى المستقل
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.gold.withOpacity(0.12),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.gold.withOpacity(0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.autorenew, color: AppTheme.goldDark, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'مسار تجديد سنوي مستقل للطلاب القدامى',
                          style: GoogleFonts.cairo(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.goldDark,
                          ),
                        ),
                        Text(
                          'لا يدخل طلبك في مفاضلة المستجدين ولا يستهلك سعتهم. يتم فحص استمرار القيد الأكاديمي وسداد الحافظة السنوية الجديدة عبر سار.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // بيانات الإقامة السابقة المسجلة
            Text(
              'بيانات الإقامة السابقة المسجلة',
              style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  _buildInfoRow(Icons.person, 'الطالب:', student.fullName),
                  _buildInfoRow(Icons.school, 'الكلية والمستوى:', '${student.college} - ${student.level}'),
                  _buildInfoRow(
                    Icons.apartment,
                    'المبنى والغرفة السابقة:',
                    state.previousResidency != null
                        ? '${state.previousResidency!['building_name']} - الغرفة (${state.previousResidency!['room_number']})'
                        : '${card.buildingName} - الغرفة (${card.roomNumber})',
                  ),
                  _buildInfoRow(
                    Icons.bed,
                    'السرير المخصص سابقاً:',
                    state.previousResidency != null
                        ? 'السرير رقم (${state.previousResidency!['bed_number']}) — ${state.previousResidency!['academic_year']}'
                        : 'السرير رقم (${card.bedNumber})',
                  ),
                  _buildInfoRow(Icons.verified, 'حالة القيد في سار:', student.enrollmentStatus, isSuccess: true),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // خيارات التجديد المتاحة
            Text(
              'اختر نوع التجديد المطلوب للعام الجديد',
              style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 12),
            _buildOptionCard(
              0,
              'البقاء في نفس الغرفة والسرير',
              'تثبيت إقامتك الحالية في مبنى ${card.buildingName} - الغرفة ${card.roomNumber}',
              Icons.check_circle_outline,
            ),
            const SizedBox(height: 10),
            _buildOptionCard(
              1,
              'تجديد مع طلب تغيير الغرفة أو المبنى',
              'تجديد الإقامة مع إتاحة اختيار مبنى أو غرفة أخرى حسب السعة المتاحة',
              Icons.swap_horiz,
            ),
            const SizedBox(height: 10),
            _buildOptionCard(
              2,
              'عدم التجديد وبدء إجراءات إخلاء الطرف',
              'تسليم الغرفة والعهد لمشرف المبنى وإلغاء حجز السرير',
              Icons.exit_to_app,
            ),
            const SizedBox(height: 24),

            // شروط التحقق التلقائي
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'حالة متطلبات التجديد السريع:',
                    style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  _buildRequirementStatus('الاستمرار الأكاديمي مسجل بسار', true),
                  _buildRequirementStatus('خلو السجل من مخالفات سكنية مانعة', true),
                  _buildRequirementStatus('تسوية جميع العهد والأثاث مع المشرف', true),
                  _buildRequirementStatus('الفحص الطبي والأمني (معفى للقدامى إلا بقرار)', true),
                ],
              ),
            ),
            const SizedBox(height: 24),

            CustomButton(
              text: _selectedRenewalOption == 2
                  ? 'الانتقال لشاشة جاهزية إخلاء الطرف'
                  : 'تأكيد طلب التجديد السنوي ومزامنة حافظة سار',
              icon: Icons.receipt_long,
              isLoading: _isLoading,
              onPressed: () async {
                if (_selectedRenewalOption == 2) {
                  Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const TransferEvictionScreen()),
                  );
                  return;
                }
                setState(() => _isLoading = true);
                try {
                  final res = await state.submitRenewalToServer(
                    preferSameRoom: _selectedRenewalOption == 0,
                  );
                  if (!mounted) return;
                  setState(() => _isLoading = false);
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(
                        'تم تسجيل طلب التجديد السنوي برقم (${res['application_number']}) بنجاح.',
                        style: GoogleFonts.cairo(),
                      ),
                      backgroundColor: AppTheme.success,
                    ),
                  );
                  Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const HafithaPaymentScreen()),
                  );
                } catch (e) {
                  if (!mounted) return;
                  setState(() => _isLoading = false);
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(e.toString().replaceFirst('Exception: ', ''), style: GoogleFonts.cairo()),
                      backgroundColor: AppTheme.crimson,
                    ),
                  );
                }
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value, {bool isSuccess = false}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Icon(icon, size: 18, color: isSuccess ? AppTheme.success : AppTheme.primaryGreen),
          const SizedBox(width: 8),
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              value,
              style: GoogleFonts.cairo(
                fontSize: 12.5,
                fontWeight: FontWeight.bold,
                color: isSuccess ? AppTheme.success : null,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildOptionCard(int index, String title, String desc, IconData icon) {
    final isSelected = _selectedRenewalOption == index;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return GlassCard(
      padding: const EdgeInsets.all(14),
      onTap: () => setState(() => _selectedRenewalOption = index),
      border: Border.all(
        color: isSelected ? AppTheme.primaryGreen : (isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
        width: isSelected ? 1.8 : 1,
      ),
      child: Row(
        children: [
          Radio<int>(
            value: index,
            groupValue: _selectedRenewalOption,
            activeColor: AppTheme.primaryGreen,
            onChanged: (val) => setState(() => _selectedRenewalOption = val ?? 0),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: GoogleFonts.cairo(
                    fontSize: 13.5,
                    fontWeight: FontWeight.bold,
                    color: isSelected ? AppTheme.primaryGreen : (isDark ? Colors.white : Colors.black87),
                  ),
                ),
                Text(
                  desc,
                  style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRequirementStatus(String text, bool isPassed) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          Icon(isPassed ? Icons.check_circle : Icons.cancel, color: isPassed ? AppTheme.success : AppTheme.crimson, size: 16),
          const SizedBox(width: 8),
          Text(text, style: GoogleFonts.cairo(fontSize: 12)),
        ],
      ),
    );
  }
}
