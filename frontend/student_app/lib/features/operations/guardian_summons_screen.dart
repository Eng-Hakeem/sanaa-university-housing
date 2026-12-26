import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class GuardianSummonsScreen extends StatelessWidget {
  const GuardianSummonsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final summonsList = state.guardianSummons;
    final student = state.currentStudent;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('استدعاءات أولياء الأمور والتواصل'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // لافتة توجيهية
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.gold.withOpacity(0.12),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.gold.withOpacity(0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.family_restroom, color: AppTheme.goldDark, size: 26),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'استدعاء وتواصل ولي الأمر والوكيل (FR-VIA-06)',
                          style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                        ),
                        Text(
                          'يتم توثيق أي استدعاء صادر من إدارة السكن لولي الأمر أو الوكيل الشرعي مع حفظ الموعد والأسباب ونتيجة الجلسة دون تكرار إدخال البيانات.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // بيانات ولي الأمر والوكيل المعتمدين للتواصل
            Text('بيانات التواصل الرسمية المعتمدة في ملفك:', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  _buildContactRow(
                    Icons.person,
                    'ولي الأمر:',
                    student.guardian != null ? '${student.guardian!.fullName} (${student.guardian!.relation})' : 'غير مسجل',
                    student.guardian?.phone ?? '',
                  ),
                  const Divider(height: 14),
                  _buildContactRow(
                    Icons.shield,
                    'الوكيل الشرعي:',
                    student.proxy != null ? '${student.proxy!.fullName} (${student.proxy!.relation})' : 'هو نفسه ولي الأمر',
                    student.proxy?.phone ?? (student.guardian?.phone ?? ''),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // قائمة الاستدعاءات المسجلة
            Text('سجل الاستدعاءات والجلسات الرسمية:', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),

            if (summonsList.isEmpty)
              Center(
                child: Padding(
                  padding: const EdgeInsets.all(30),
                  child: Column(
                    children: [
                      Icon(Icons.check_circle_outline, size: 50, color: AppTheme.success.withOpacity(0.6)),
                      const SizedBox(height: 10),
                      Text('لا توجد أي استدعاءات مسجلة على ملفك', style: GoogleFonts.cairo(fontSize: 13, color: AppTheme.lightTextSecondary)),
                    ],
                  ),
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: summonsList.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 12),
                itemBuilder: (ctx, i) {
                  final s = summonsList[i];
                  final isDone = s.status.contains('تم الحضور') || s.status.contains('مغلق');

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
                                  padding: const EdgeInsets.all(6),
                                  decoration: BoxDecoration(
                                    color: (isDone ? AppTheme.success : AppTheme.goldDark).withOpacity(0.12),
                                    borderRadius: BorderRadius.circular(8),
                                  ),
                                  child: Icon(Icons.event_note, color: isDone ? AppTheme.success : AppTheme.goldDark, size: 20),
                                ),
                                const SizedBox(width: 8),
                                Text(s.id, style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
                              ],
                            ),
                            AppBadge(text: s.status, color: isDone ? AppTheme.success : AppTheme.warning),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'المستدعى: ${s.summonsFor}',
                          style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'الموعد المحدد: ${Formatters.formatDate(s.appointmentDate)} - الساعة ${s.appointmentTime}',
                          style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 6),
                        Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: isDark ? Colors.black26 : const Color(0xFFF8FAFC),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('سبب الاستدعاء:', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                              Text(s.reason, style: GoogleFonts.cairo(fontSize: 12)),
                            ],
                          ),
                        ),
                        if (s.outcomeNotes != null) ...[
                          const SizedBox(height: 8),
                          Container(
                            padding: const EdgeInsets.all(10),
                            decoration: BoxDecoration(
                              color: AppTheme.success.withOpacity(0.08),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(color: AppTheme.success.withOpacity(0.2)),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('نتيجة المقابلة والجلسة:', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.success)),
                                Text(s.outcomeNotes!, style: GoogleFonts.cairo(fontSize: 11.5)),
                              ],
                            ),
                          ),
                        ],
                        const Divider(height: 16),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text('الجهة الصادرة: ${s.issuedBy}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                            Text('بتاريخ: ${Formatters.formatDate(s.issuedAt)}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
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

  Widget _buildContactRow(IconData icon, String title, String name, String phone) {
    return Row(
      children: [
        Icon(icon, size: 20, color: AppTheme.primaryGreen),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
              Text(name, style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
            ],
          ),
        ),
        if (phone.isNotEmpty)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color: AppTheme.primaryGreen.withOpacity(0.1),
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(phone, style: GoogleFonts.sourceCodePro(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
          ),
      ],
    );
  }
}
