import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/models/request_models.dart';
import '../../data/providers/app_state_provider.dart';

class AppealsScreen extends StatefulWidget {
  const AppealsScreen({super.key});

  @override
  State<AppealsScreen> createState() => _AppealsScreenState();
}

class _AppealsScreenState extends State<AppealsScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  final _targetDecisionController = TextEditingController();
  final _reasonController = TextEditingController();
  String _selectedAppealType = 'اعتراض على نتيجة الفحص الطبي';
  final List<String> _attachedFiles = [];
  bool _isSubmitting = false;

  final List<String> _appealTypes = [
    'اعتراض على نتيجة الفحص الطبي',
    'اعتراض على قرار المراجعة الأمنية',
    'اعتراض على احتساب نقاط المفاضلة',
    'اعتراض على مخالفة أو غرامة سكنية',
    'تظلم إداري عام لشؤون الطلاب',
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    _targetDecisionController.dispose();
    _reasonController.dispose();
    super.dispose();
  }

  String _mapAppealCode(String label) {
    if (label.contains('طبي')) return 'MEDICAL';
    if (label.contains('أمن')) return 'SECURITY';
    if (label.contains('مخالفة') || label.contains('غرامة')) return 'VIOLATION';
    return 'ADMINISTRATIVE';
  }

  void _handleSubmitAppeal() async {
    if (_reasonController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('يرجى كتابة أسباب ومبررات التظلم بوضوح', style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.crimson,
        ),
      );
      return;
    }

    setState(() => _isSubmitting = true);
    try {
      await context.read<AppStateProvider>().submitAppealToServer(
            appealTypeCode: _mapAppealCode(_selectedAppealType),
            statement: _reasonController.text.trim(),
          );
      if (!mounted) return;
      setState(() {
        _isSubmitting = false;
        _reasonController.clear();
        _targetDecisionController.clear();
        _attachedFiles.clear();
      });
      _tabController.animateTo(0);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('تم تسجيل ورفع التظلم رسمياً إلى نيابة شؤون الطلاب بنجاح.', style: GoogleFonts.cairo()),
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
    final appeals = state.appeals;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('مركز التظلمات والاعتراضات الرسمية'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          unselectedLabelColor: AppTheme.lightTextSecondary,
          indicatorColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          tabs: [
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.history, size: 18),
                  const SizedBox(width: 6),
                  Text('التظلمات المسجلة (${appeals.length})', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                ],
              ),
            ),
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.post_add, size: 18),
                  const SizedBox(width: 6),
                  Text('تقديم تظلم جديد', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                ],
              ),
            ),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          // تبويب قائمة التظلمات والقرارات
          _buildAppealsListTab(appeals, isDark),

          // تبويب نموذج تقديم تظلم جديد
          _buildNewAppealTab(isDark),
        ],
      ),
    );
  }

  Widget _buildAppealsListTab(List<AppealModel> appeals, bool isDark) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // لافتة تعريفية بحوكمة البت في التظلمات
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppTheme.primaryGreen.withOpacity(0.08),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.gavel, color: AppTheme.primaryGreen, size: 26),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'حوكمة القرارات والبت في التظلمات',
                        style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                      ),
                      Text(
                        'تصدر قرارات البت في تظلمات الفحص الطبي والمراجعة الأمنية والمفاضلة حصرياً من (مسؤول النظام / نيابة شؤون الطلاب) بصلاحية رقابية موحدة.',
                        style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          Text('سجل التظلمات ومتابعة البت:', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),

          if (appeals.isEmpty)
            Center(
              child: Padding(
                padding: const EdgeInsets.all(40),
                child: Column(
                  children: [
                    Icon(Icons.assignment_turned_in_outlined, size: 50, color: Colors.grey.shade400),
                    const SizedBox(height: 12),
                    Text('لا توجد أي تظلمات مسجلة حالياً', style: GoogleFonts.cairo(fontSize: 14, color: AppTheme.lightTextSecondary)),
                  ],
                ),
              ),
            )
          else
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: appeals.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 14),
              itemBuilder: (ctx, i) {
                final a = appeals[i];
                final isAccepted = a.isAccepted;
                final isPending = a.isPending;

                Color badgeColor = isAccepted
                    ? AppTheme.success
                    : (isPending ? AppTheme.warning : AppTheme.crimson);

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
                                  color: badgeColor.withOpacity(0.12),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Icon(Icons.policy, color: badgeColor, size: 20),
                              ),
                              const SizedBox(width: 8),
                              Text(
                                a.id,
                                style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold),
                              ),
                            ],
                          ),
                          AppBadge(text: a.status, color: badgeColor),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        a.appealType,
                        style: GoogleFonts.cairo(
                          fontSize: 14,
                          fontWeight: FontWeight.bold,
                          color: isDark ? AppTheme.goldLight : AppTheme.goldDark,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'القرار المعترض عليه: ${a.targetDecision}',
                        style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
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
                            Text('مبررات التظلم:', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                            Text(a.reason, style: GoogleFonts.cairo(fontSize: 12)),
                          ],
                        ),
                      ),
                      if (a.decisionReason != null) ...[
                        const SizedBox(height: 10),
                        Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: AppTheme.success.withOpacity(0.08),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: AppTheme.success.withOpacity(0.3)),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  const Icon(Icons.check_circle, color: AppTheme.success, size: 16),
                                  const SizedBox(width: 6),
                                  Text(
                                    'قرار نيابة شؤون الطلاب:',
                                    style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.success),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 3),
                              Text(a.decisionReason!, style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.w600)),
                              const SizedBox(height: 4),
                              Text(
                                'صاحب القرار: ${a.decidedBy ?? "مسؤول النظام / نيابة شؤون الطلاب"} • ${a.decidedAt != null ? Formatters.formatDate(a.decidedAt!) : ""}',
                                style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.lightTextSecondary),
                              ),
                            ],
                          ),
                        ),
                      ],
                      const Divider(height: 18),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            'تاريخ التقديم: ${Formatters.formatDate(a.submittedAt)}',
                            style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                          ),
                          if (a.attachments.isNotEmpty)
                            Row(
                              children: [
                                const Icon(Icons.attach_file, size: 14, color: AppTheme.primaryGreen),
                                Text(
                                  '${a.attachments.length} مرفقات داعمة',
                                  style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.primaryGreen, fontWeight: FontWeight.w600),
                                ),
                              ],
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
    );
  }

  Widget _buildNewAppealTab(bool isDark) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('تقديم تظلم أو اعتراض رسمي', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          Text(
            'يرجى توضيح سبب التظلم بدقة وإرفاق أي تقارير أو وثائق رسمية تثبت صحة الاعتراض.',
            style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
          ),
          const SizedBox(height: 18),

          // نوع التظلم
          Text('نوع التظلم أو الاعتراض *', style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          DropdownButtonFormField<String>(
            value: _selectedAppealType,
            items: _appealTypes
                .map((t) => DropdownMenuItem(
                      value: t,
                      child: Text(t, style: GoogleFonts.cairo(fontSize: 13)),
                    ))
                .toList(),
            onChanged: (val) => setState(() => _selectedAppealType = val!),
            decoration: InputDecoration(
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
            ),
          ),
          const SizedBox(height: 14),

          // مرجع القرار المعترض عليه
          CustomTextField(
            label: 'القرار أو المعاملة المعترض عليها (اختياري)',
            hint: 'مثال: قرار الفحص الطبي v1 / نقاط المفاضلة للدفعة الأولى',
            controller: _targetDecisionController,
            prefixIcon: Icons.bookmark_border,
          ),
          const SizedBox(height: 14),

          // أسباب ومبررات التظلم
          CustomTextField(
            label: 'تفاصيل ومبررات التظلم *',
            hint: 'اشرح تفاصيل الاعتراض والوقائع والظروف التي تستدعي إعادة النظر...',
            controller: _reasonController,
            maxLines: 4,
            prefixIcon: Icons.edit_note,
          ),
          const SizedBox(height: 16),

          // المرفقات والتقارير الداعمة
          Text('المرفقات والتقارير الداعمة (تقارير طبية، إثبات سكن، شهادات)', style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Row(
            children: [
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: isDark ? AppTheme.darkSurfaceElevated : Colors.grey.shade200,
                  foregroundColor: isDark ? Colors.white : Colors.black87,
                  elevation: 0,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                onPressed: () {
                  setState(() {
                    _attachedFiles.add('report_doc_${_attachedFiles.length + 1}.pdf');
                  });
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text('تم إرفاق تقرير داعم جديد بنجاح', style: GoogleFonts.cairo())),
                  );
                },
                icon: const Icon(Icons.attach_file, size: 18),
                label: Text('إضافة ملف / تقرير PDF', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
              ),
            ],
          ),
          if (_attachedFiles.isNotEmpty) ...[
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: _attachedFiles.map((f) {
                return Chip(
                  label: Text(f, style: GoogleFonts.cairo(fontSize: 11)),
                  deleteIcon: const Icon(Icons.close, size: 16),
                  onDeleted: () => setState(() => _attachedFiles.remove(f)),
                );
              }).toList(),
            ),
          ],
          const SizedBox(height: 24),

          // زر الإرسال
          CustomButton(
            text: 'رفع التظلم رسمياً لنيابة شؤون الطلاب',
            icon: Icons.send,
            isLoading: _isSubmitting,
            onPressed: _handleSubmitAppeal,
          ),
          const SizedBox(height: 30),
        ],
      ),
    );
  }
}
