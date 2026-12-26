import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class MedicalSecurityScreen extends StatefulWidget {
  const MedicalSecurityScreen({super.key});

  @override
  State<MedicalSecurityScreen> createState() => _MedicalSecurityScreenState();
}

class _MedicalSecurityScreenState extends State<MedicalSecurityScreen> {
  final _appealReasonController = TextEditingController();

  @override
  void dispose() {
    _appealReasonController.dispose();
    super.dispose();
  }

  void _showAppealDialog(String type) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Text(
          'تقديم تظلم إلى مسؤول النظام وشؤون الطلاب',
          style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 15),
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'نوع التظلم: اعتراض على قرار ($type)',
              style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.w600, color: AppTheme.primaryGreen),
            ),
            const SizedBox(height: 12),
            CustomTextField(
              label: 'أسباب ومبررات التظلم',
              hint: 'اكتب الأسباب والظروف والتقارير الداعمة...',
              controller: _appealReasonController,
              maxLines: 3,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: Text('إلغاء', style: GoogleFonts.cairo()),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.primaryGreen),
            onPressed: () async {
              Navigator.pop(ctx);
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text('تم رفع التظلم رسمياً إلى مسؤول النظام وشؤون الطلاب للبت فيه.', style: GoogleFonts.cairo()),
                  backgroundColor: AppTheme.success,
                ),
              );
            },
            child: Text('إرسال التظلم', style: GoogleFonts.cairo(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final med = state.application.medicalCheck;
    final sec = state.application.securityCheck;

    return Scaffold(
      appBar: AppBar(
        title: const Text('الفحص الطبي والموافقة الأمنية'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 1. بطاقة الفحص الطبي
            Text('1. نتيجة الفحص الطبي (مستشفى الجامعة)', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: AppTheme.primaryGreen.withOpacity(0.1),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: const Icon(Icons.medical_services, color: AppTheme.primaryGreen, size: 20),
                          ),
                          const SizedBox(width: 10),
                          Text(
                            med?.hospitalName ?? 'مستشفى جامعة صنعاء',
                            style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                      AppBadge(text: med?.status ?? 'لائق'),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildDetailRow('تاريخ الفحص والاعتماد:', '2026/08/18م'),
                  _buildDetailRow('ملاحظات الفحص العامة:', med?.doctorNotes ?? 'اجتياز الفحص الطبي السريري والمخبري بنجاح'),
                  _buildDetailRow('حماية الخصوصية:', 'التفاصيل التشخيصية مشفرة ومحجوبة وفق لائحة النظام'),
                  const Divider(height: 20),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'هل لديك اعتراض على النتيجة الطبية؟',
                        style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                      ),
                      TextButton(
                        onPressed: () => _showAppealDialog('الفحص الطبي'),
                        child: Text('تقديم تظلم طبي', style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.crimson)),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // 2. بطاقة الموافقة الأمنية
            Text('2. نتيجة المراجعة الأمنية (الحرس الجامعي)', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: AppTheme.gold.withOpacity(0.12),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: const Icon(Icons.shield, color: AppTheme.goldDark, size: 20),
                          ),
                          const SizedBox(width: 10),
                          Text(
                            'إدارة الحرس الجامعي',
                            style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                      AppBadge(text: sec?.status ?? 'موافقة'),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildDetailRow('المراجع المعتمد:', sec?.reviewerName ?? 'موظف الحرس الجامعي المعتمد'),
                  _buildDetailRow('تاريخ المراجعة والقرار:', '2026/08/20م'),
                  _buildDetailRow('القرار المسجل:', sec?.notes ?? 'تمت المراجعة الأمنية والموافقة'),
                  const Divider(height: 20),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'جهة البت في التظلمات والاستثناءات:',
                        style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: AppTheme.primaryGreen.withOpacity(0.1),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          'مسؤول النظام وشؤون الطلاب',
                          style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDetailRow(String label, String val) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 130,
            child: Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          ),
          Expanded(
            child: Text(val, style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.w600)),
          ),
        ],
      ),
    );
  }
}
