import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/models/request_models.dart';
import '../../data/providers/app_state_provider.dart';

class OfficialCertificatesScreen extends StatelessWidget {
  const OfficialCertificatesScreen({super.key});

  void _showCertificatePreview(BuildContext context, OfficialCertificateModel cert, dynamic student, dynamic card, bool isDark) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Container(
        height: MediaQuery.of(context).size.height * 0.88,
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: isDark ? AppTheme.darkSurface : Colors.white,
          borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
        ),
        child: Column(
          children: [
            Center(
              child: Container(width: 40, height: 4, decoration: BoxDecoration(color: Colors.grey.shade400, borderRadius: BorderRadius.circular(2))),
            ),
            const SizedBox(height: 14),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('معاينة الوثيقة الرسمية المعتمدة', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
                IconButton(onPressed: () => Navigator.pop(ctx), icon: const Icon(Icons.close)),
              ],
            ),
            const Divider(height: 16),

            // الوثيقة الرسمية
            Expanded(
              child: SingleChildScrollView(
                child: Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppTheme.gold, width: 1.5),
                    boxShadow: [
                      BoxShadow(color: Colors.black.withOpacity(0.06), blurRadius: 12),
                    ],
                  ),
                  child: Column(
                    children: [
                      // ترويسة الوثيقة
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('الجمهورية اليمنية', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.black87)),
                              Text('جامعة صنعاء', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                              Text('نيابة شؤون الطلاب', style: GoogleFonts.cairo(fontSize: 10.5, color: Colors.black87)),
                              Text('الإدارة العامة للإسكان الطلابي', style: GoogleFonts.cairo(fontSize: 10, color: Colors.black54)),
                            ],
                          ),
                          Container(
                            width: 55,
                            height: 55,
                            padding: const EdgeInsets.all(2),
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              border: Border.all(color: AppTheme.gold),
                            ),
                            child: Image.asset(AppConstants.universityLogo, fit: BoxFit.contain),
                          ),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text('الرقم: ${cert.certificateNumber}', style: GoogleFonts.sourceCodePro(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.black87)),
                              Text('التاريخ: ${Formatters.formatDate(cert.issueDate)}', style: GoogleFonts.cairo(fontSize: 10, color: Colors.black87)),
                              Text('الموافق: ${cert.hijriDate}', style: GoogleFonts.cairo(fontSize: 10, color: Colors.black54)),
                            ],
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Container(height: 1.5, color: AppTheme.gold),
                      const SizedBox(height: 16),

                      // عنوان الوثيقة
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
                        decoration: BoxDecoration(
                          color: AppTheme.primaryGreen.withOpacity(0.08),
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
                        ),
                        child: Text(
                          cert.title,
                          style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                        ),
                      ),
                      const SizedBox(height: 16),

                      // نص الوثيقة
                      Text(
                        'تشهد الإدارة العامة للإسكان الطلابي بنيابة شؤون الطلاب - جامعة صنعاء بأن الطالب الموضح بياناته أدناه مقيد ومسكن رسمياً في السكن الجامعي للعام الدراسي (${cert.academicYear}):',
                        style: GoogleFonts.cairo(fontSize: 12, color: Colors.black87, height: 1.6),
                        textAlign: TextAlign.justify,
                      ),
                      const SizedBox(height: 14),

                      // جدول بيانات الطالب والموقع
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: const Color(0xFFF8FAFC),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: Colors.grey.shade300),
                        ),
                        child: Column(
                          children: [
                            _buildDocTableRow('اسم الطالب الرباعي:', student.fullName),
                            _buildDocTableRow('الرقم الجامعي (SAR):', student.universityId),
                            _buildDocTableRow('الكلية والتخصص:', '${student.college} - ${student.major}'),
                            _buildDocTableRow('المستوى الدراسي:', student.level),
                            _buildDocTableRow('الفرع والمجمع السكني:', student.branchName),
                            _buildDocTableRow('المبنى والغرفة والسرير:', '${card.buildingName} - غرفة (${card.roomNumber}) - سرير (${card.bedNumber})'),
                            _buildDocTableRow('حالة القيد والانتظام:', student.enrollmentStatus),
                          ],
                        ),
                      ),
                      const SizedBox(height: 14),

                      Text(
                        'وقد مُنح هذه الإفادة بناءً على طلبه لتقديمها إلى الجهات المعنية ذات العلاقة دون أي مسؤولية على الجامعة فيما يخالف القوانين واللوائح السكنية.',
                        style: GoogleFonts.cairo(fontSize: 11.5, color: Colors.black87, height: 1.5),
                        textAlign: TextAlign.justify,
                      ),
                      const SizedBox(height: 20),

                      // قسم التوقيع والختم و QR
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          // رمز التحقق الإلكتروني QR
                          Column(
                            children: [
                              Container(
                                padding: const EdgeInsets.all(4),
                                decoration: BoxDecoration(border: Border.all(color: Colors.grey.shade300), borderRadius: BorderRadius.circular(6)),
                                child: QrImageView(data: cert.qrPayload, size: 65),
                              ),
                              const SizedBox(height: 2),
                              Text('رمز التحقق الرقمي', style: GoogleFonts.cairo(fontSize: 9, color: Colors.black54)),
                              Text(cert.verificationCode, style: GoogleFonts.sourceCodePro(fontSize: 8.5, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                            ],
                          ),

                          // الختم والتوقيع
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Text('مدير عام الإسكان الجامعي', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.black87)),
                              const SizedBox(height: 4),
                              Text('Dr. M. Al-Shameeri', style: GoogleFonts.caveat(fontSize: 18, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                              Text('د. محمد الشميري', style: GoogleFonts.cairo(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.black87)),
                              Container(
                                margin: const EdgeInsets.only(top: 4),
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                decoration: BoxDecoration(border: Border.all(color: AppTheme.gold), borderRadius: BorderRadius.circular(4)),
                                child: Text('معتمد بالختم الإلكتروني', style: GoogleFonts.cairo(fontSize: 8.5, color: AppTheme.goldDark, fontWeight: FontWeight.bold)),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 14),

            // أزرار الطباعة والتنزيل
            Row(
              children: [
                Expanded(
                  child: CustomButton(
                    text: 'تحميل الوثيقة (PDF)',
                    icon: Icons.download,
                    onPressed: () {
                      Navigator.pop(ctx);
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('تم تنزيل الوثيقة الرسمية بصيغة PDF عالية الدقة.', style: GoogleFonts.cairo()), backgroundColor: AppTheme.success),
                      );
                    },
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: CustomButton(
                    text: 'طباعة مباشرة',
                    icon: Icons.print,
                    isOutlined: true,
                    onPressed: () {
                      Navigator.pop(ctx);
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('تم إرسال الوثيقة لأمر الطباعة.', style: GoogleFonts.cairo()), backgroundColor: AppTheme.primaryGreen),
                      );
                    },
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDocTableRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2.5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 130, child: Text(label, style: GoogleFonts.cairo(fontSize: 10.5, color: Colors.black54))),
          Expanded(child: Text(value, style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.black87))),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final certs = state.certificates;
    final student = state.currentStudent;
    final card = state.housingCard;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('الوثائق والإفادات السكنية الرسمية'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // لافتة توجيهية عن صحة الوثائق والختم الإلكتروني
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primaryGreen.withOpacity(0.08),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.verified, color: AppTheme.primaryGreen, size: 26),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'منظومة الوثائق والسندات الرسمية (FR-SUP-12)',
                          style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                        ),
                        Text(
                          'جميع الإفادات والعقود وسندات إخلاء الطرف تصدر بقوالب معتمدة ومختومة إلكترونياً ومزودة برمز QR فريد يتيح للجهات التحقق الفوري من صحة الوثيقة.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            Text('الوثائق والإفادات المتاحة لملفك السكني:', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),

            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: certs.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 12),
              itemBuilder: (ctx, i) {
                final c = certs[i];

                return GlassCard(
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
                                child: const Icon(Icons.description, color: AppTheme.goldDark, size: 22),
                              ),
                              const SizedBox(width: 10),
                              Text(
                                c.title,
                                style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold),
                              ),
                            ],
                          ),
                          AppBadge(text: c.status, color: AppTheme.success),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Text('رقم الوثيقة: ${c.certificateNumber} • العام: ${c.academicYear}', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
                      Text('تاريخ الإصدار: ${Formatters.formatDate(c.issueDate)} (${c.hijriDate})', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                      Text('كود التحقق: ${c.verificationCode}', style: GoogleFonts.sourceCodePro(fontSize: 11.5, color: AppTheme.primaryGreen, fontWeight: FontWeight.bold)),
                      const Divider(height: 18),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.end,
                        children: [
                          OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              foregroundColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
                              side: BorderSide(color: isDark ? AppTheme.gold : AppTheme.primaryGreen),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            onPressed: () => _showCertificatePreview(context, c, student, card, isDark),
                            icon: const Icon(Icons.visibility, size: 16),
                            label: Text('معاينة وطباعة الوثيقة', style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold)),
                          ),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}
