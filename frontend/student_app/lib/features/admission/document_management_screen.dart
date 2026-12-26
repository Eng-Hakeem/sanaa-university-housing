import 'dart:convert';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';

class DocumentManagementScreen extends StatelessWidget {
  const DocumentManagementScreen({super.key});

  void _showUploadDialog(BuildContext context, String docId, String docTitle) {
    final noteCtrl = TextEditingController();
    PlatformFile? pickedFile;
    bool uploading = false;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          title: Text(
            'رفع إصدار جديد: $docTitle',
            style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 15.5),
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.primaryGreen,
                  side: const BorderSide(color: AppTheme.primaryGreen),
                  padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 12),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
                icon: const Icon(Icons.attach_file),
                label: Text(
                  pickedFile == null ? 'اختر ملف الوثيقة من جهازك (PDF / JPG / PNG)' : 'تغيير الملف المختار',
                  style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold),
                ),
                onPressed: uploading
                    ? null
                    : () async {
                        final res = await FilePicker.platform.pickFiles(
                          type: FileType.custom,
                          allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
                          withData: true,
                        );
                        if (res != null && res.files.isNotEmpty) {
                          final f = res.files.first;
                          if (f.size > 5 * 1024 * 1024) {
                            if (context.mounted) {
                              HciFeedback.error(context, 'حجم الملف يتجاوز 5 ميجابايت؛ يرجى اختيار ملف أصغر.');
                            }
                            return;
                          }
                          setDialogState(() => pickedFile = f);
                        }
                      },
              ),
              if (pickedFile != null) ...[
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: AppTheme.success.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.check_circle, color: AppTheme.success, size: 18),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          '${pickedFile!.name} (${(pickedFile!.size / 1024).ceil()} ك.ب)',
                          style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.success),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 12),
              CustomTextField(
                label: 'ملاحظة على الوثيقة (اختياري)',
                hint: 'مثال: صورة واضحة للبطاقة وجهين...',
                controller: noteCtrl,
                prefixIcon: Icons.notes,
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: uploading ? null : () => Navigator.pop(ctx),
              child: Text('إلغاء', style: GoogleFonts.cairo()),
            ),
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.primaryGreen, foregroundColor: Colors.white),
              icon: const Icon(Icons.cloud_upload, size: 18),
              label: Text(uploading ? 'جاري الرفع...' : 'رفع وحفظ الإصدار', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
              onPressed: (uploading || pickedFile == null || pickedFile!.bytes == null)
                  ? null
                  : () async {
                      setDialogState(() => uploading = true);
                      try {
                        await context.read<AppStateProvider>().uploadDocumentVersionToServer(
                              docId: docId,
                              filename: pickedFile!.name,
                              fileBase64: base64Encode(pickedFile!.bytes!),
                            );
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (context.mounted) {
                          HciFeedback.success(context, 'تم رفع الملف (${pickedFile!.name}) للوثيقة ($docTitle) بنجاح.');
                        }
                      } catch (e) {
                        setDialogState(() => uploading = false);
                        if (context.mounted) {
                          HciFeedback.error(context, e.toString().replaceFirst('Exception: ', ''));
                        }
                      }
                    },
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final docs = state.application.documents;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('إدارة وتدقيق وثائق التسكين'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primaryGreen.withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primaryGreen.withValues(alpha: 0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.folder_shared, color: AppTheme.primaryGreen, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'يتم مراجعة الوثائق وتدقيقها من موظف التسجيل ولجنة القبول مع حفظ سجل الإصدارات السابقة (DocumentVersion) عند استبدال أي وثيقة (FR-APP-09..12).',
                      style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
            Text(
              'الوثائق المرتبطة بالطلب الحالي (${docs.length})',
              style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 12),
            if (docs.isEmpty)
              GlassCard(
                padding: const EdgeInsets.all(24),
                child: Center(
                  child: Text(
                    'لا توجد وثائق مسجلة بعد؛ قم بتقديم طلب التسكين أولاً.',
                    style: GoogleFonts.cairo(fontSize: 13, color: AppTheme.lightTextSecondary),
                  ),
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: docs.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 12),
                itemBuilder: (ctx, i) {
                  final d = docs[i];
                  return GlassCard(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Row(
                                children: [
                                  Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: AppTheme.primaryGreen.withValues(alpha: 0.1),
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: const Icon(Icons.description, color: AppTheme.primaryGreen, size: 20),
                                  ),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: Text(
                                      d.title,
                                      style: GoogleFonts.cairo(
                                        fontSize: 14,
                                        fontWeight: FontWeight.bold,
                                        color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            AppBadge(text: d.status),
                          ],
                        ),
                        if (d.rejectReason != null && d.rejectReason!.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: AppTheme.crimson.withValues(alpha: 0.08),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              'سبب الرفض والملاحظة: ${d.rejectReason}',
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.crimson, fontWeight: FontWeight.w700),
                            ),
                          ),
                        ],
                        const SizedBox(height: 10),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'الإصدار الحالي: v${d.version}',
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                            ),
                            Text(
                              'تاريخ الرفع: ${Formatters.formatDate(d.uploadedAt)}',
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                            ),
                          ],
                        ),
                        const Divider(height: 20),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: ElevatedButton.icon(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppTheme.primaryGreen,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                            ),
                            onPressed: () => _showUploadDialog(context, d.id, d.title),
                            icon: const Icon(Icons.cloud_upload_outlined, size: 16),
                            label: Text('رفع / استبدال بإصدار جديد', style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold)),
                          ),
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
