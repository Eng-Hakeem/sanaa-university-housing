import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class ThirdPartyHostScreen extends StatefulWidget {
  const ThirdPartyHostScreen({super.key});

  @override
  State<ThirdPartyHostScreen> createState() => _ThirdPartyHostScreenState();
}

class _ThirdPartyHostScreenState extends State<ThirdPartyHostScreen> {
  final _guestIdController = TextEditingController();
  final _guestNationalIdController = TextEditingController();
  final _guestNameController = TextEditingController();
  final _guestPhoneController = TextEditingController();
  final _guestGovController = TextEditingController(text: 'تعز');
  final _justificationController = TextEditingController();

  bool _isSubmitting = false;

  @override
  void dispose() {
    _guestIdController.dispose();
    _guestNationalIdController.dispose();
    _guestNameController.dispose();
    _guestPhoneController.dispose();
    _guestGovController.dispose();
    _justificationController.dispose();
    super.dispose();
  }

  Future<void> _submitHostingRequest(AppStateProvider state) async {
    if (_guestIdController.text.trim().isEmpty ||
        _guestNationalIdController.text.trim().isEmpty ||
        _guestNameController.text.trim().isEmpty ||
        _justificationController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('يرجى استكمال بيانات الطالب الضيف ومبررات الاستضافة.', style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.crimson,
        ),
      );
      return;
    }

    setState(() => _isSubmitting = true);
    try {
      await state.submitHostingRequestToServer(
        guestUniversityId: _guestIdController.text.trim(),
        guestNationalId: _guestNationalIdController.text.trim(),
        guestFullName: _guestNameController.text.trim(),
        guestPhone: _guestPhoneController.text.trim(),
        guestGovernorate: _guestGovController.text.trim(),
        justification: _justificationController.text.trim(),
      );
      if (!mounted) return;
      setState(() => _isSubmitting = false);
      _guestIdController.clear();
      _guestNationalIdController.clear();
      _guestNameController.clear();
      _guestPhoneController.clear();
      _justificationController.clear();

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'تم تسجيل طلب الاستضافة رسمياً وبانتظار موافقة زميلك المقيم في الغرفة من حسابه (FR-HOU-18).',
            style: GoogleFonts.cairo(),
          ),
          backgroundColor: AppTheme.success,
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
    final card = state.housingCard;
    final roommates = state.roommates;
    final pendingConsents = state.pendingHostingConsents;
    final myRequests = state.hostingRequests;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('استضافة طرف ثالث وموافقة شاغلي الغرفة'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ضوابط الاستضافة وفق المتطلبات (FR-HOU-17..20 / C-11)
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFF0284C7).withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFF0284C7).withValues(alpha: 0.4)),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.info_outline, color: Color(0xFF0284C7), size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      '1. يشترط وجود شاغلين نشطين على الأقل في الغرفة وموافقة كل شاغل على حدة من حسابه المستقل.\n2. بعد اكتمال موافقة شاغلي الغرفة يُحول الضيف لمسار قبول مستجد كامل مرتبط بالغرفة (سار + فحص + أمن + سداد).',
                      style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 18),

            // 1. صندوق طلبات موافقة الزملاء الواردة للطالب الحالي
            if (pendingConsents.isNotEmpty) ...[
              Text('طلبات استضافة بانتظار موافقتك كشاغل للغرفة:', style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold, color: AppTheme.goldDark)),
              const SizedBox(height: 10),
              ...pendingConsents.map((hc) {
                final approvalId = (hc['id'] as num).toInt();
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: GlassCard(
                    padding: const EdgeInsets.all(14),
                    border: Border.all(color: AppTheme.gold, width: 1.4),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'طلب مقدم من زميلك: ${hc['host_student_name']}',
                          style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                        ),
                        Text(
                          'الضيف المقترح: ${hc['guest_full_name']} (${hc['guest_university_id']})',
                          style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.primaryGreen, fontWeight: FontWeight.w600),
                        ),
                        Text(
                          'المبرر: ${hc['justification']}',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                        ),
                        const SizedBox(height: 10),
                        Row(
                          children: [
                            Expanded(
                              child: ElevatedButton.icon(
                                style: ElevatedButton.styleFrom(backgroundColor: AppTheme.success, foregroundColor: Colors.white),
                                icon: const Icon(Icons.check, size: 16),
                                label: Text('موافق', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                                onPressed: () => state.respondToHostingConsentOnServer(approvalId: approvalId, decision: 'APPROVED'),
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: OutlinedButton.icon(
                                icon: const Icon(Icons.close, size: 16, color: AppTheme.crimson),
                                label: Text('غير موافق', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.crimson)),
                                onPressed: () => state.respondToHostingConsentOnServer(approvalId: approvalId, decision: 'REJECTED'),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                );
              }),
              const SizedBox(height: 12),
            ],

            // 2. بيانات الغرفة المضيفة الحالية
            Text('بيانات الغرفة المضيفة وشاغليها النشطين', style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  _buildRoomRow('المبنى والغرفة:', '${card.buildingName} — غرفة (${card.roomNumber})'),
                  _buildRoomRow('المقيم الداعي (أنت):', state.currentStudent.fullName),
                  if (roommates.isEmpty)
                    _buildRoomRow('زملاء الغرفة النشطون:', 'لا يوجد شاغل ثانٍ نشط حالياً')
                  else
                    ...roommates.map((rm) => _buildRoomRow(
                          'زميل الغرفة النشط:',
                          '${rm['full_name']} (${rm['university_id']})',
                        )),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // 3. نموذج تقديم طلب استضافة جديد
            Text('تقديم طلب استضافة لطالب مقيد في سار', style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            CustomTextField(
              label: 'الرقم الجامعي للضيف (SAR ID) *',
              controller: _guestIdController,
              prefixIcon: Icons.badge,
              keyboardType: TextInputType.number,
            ),
            const SizedBox(height: 10),
            CustomTextField(
              label: 'الرقم الوطني للضيف *',
              controller: _guestNationalIdController,
              prefixIcon: Icons.credit_card,
            ),
            const SizedBox(height: 10),
            CustomTextField(
              label: 'اسم الطالب الضيف الرباعي *',
              controller: _guestNameController,
              prefixIcon: Icons.person,
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: CustomTextField(
                    label: 'هاتف الضيف *',
                    controller: _guestPhoneController,
                    prefixIcon: Icons.phone,
                    keyboardType: TextInputType.phone,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: CustomTextField(
                    label: 'محافظة الضيف *',
                    controller: _guestGovController,
                    prefixIcon: Icons.location_city,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            CustomTextField(
              label: 'مبررات طلب الاستضافة *',
              hint: 'مثال: شقيق / زميل كلية مقيد منتظم...',
              controller: _justificationController,
              prefixIcon: Icons.notes,
            ),
            const SizedBox(height: 16),
            CustomButton(
              text: 'إرسال طلب الاستضافة بانتظار موافقة زميل الغرفة',
              icon: Icons.send,
              isLoading: _isSubmitting,
              onPressed: () => _submitHostingRequest(state),
            ),
            const SizedBox(height: 24),

            // 4. سجل طلبات الاستضافة المرسلة وحالة موافقات المقيمين
            if (myRequests.isNotEmpty) ...[
              Text('طلبات الاستضافة المسجلة لغرفتك:', style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              ...myRequests.map((hr) {
                final approvals = (hr['approvals'] as List?) ?? [];
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: GlassCard(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                '${hr['guest_full_name']} (${hr['guest_university_id']})',
                                style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold),
                              ),
                            ),
                            AppBadge(text: (hr['status_display'] ?? '').toString()),
                          ],
                        ),
                        const Divider(height: 16),
                        ...approvals.map((ap) {
                          final m = ap as Map;
                          return Padding(
                            padding: const EdgeInsets.symmetric(vertical: 2),
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text('${m['resident_name']}', style: GoogleFonts.cairo(fontSize: 12)),
                                Text(
                                  '${m['decision_display']}',
                                  style: GoogleFonts.cairo(
                                    fontSize: 11.5,
                                    fontWeight: FontWeight.bold,
                                    color: m['decision'] == 'APPROVED' ? AppTheme.success : AppTheme.warning,
                                  ),
                                ),
                              ],
                            ),
                          );
                        }),
                      ],
                    ),
                  ),
                );
              }),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildRoomRow(String label, String val) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          Flexible(
            child: Text(val, style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold), textAlign: TextAlign.end),
          ),
        ],
      ),
    );
  }
}
