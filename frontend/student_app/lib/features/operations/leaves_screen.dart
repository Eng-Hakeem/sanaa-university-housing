import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';

class LeavesScreen extends StatefulWidget {
  const LeavesScreen({super.key});

  @override
  State<LeavesScreen> createState() => _LeavesScreenState();
}

class _LeavesScreenState extends State<LeavesScreen> {
  String _selectedType = AppConstants.leaveTypes.first;
  final _reasonController = TextEditingController();
  final _destinationController = TextEditingController();
  DateTime _startDate = DateTime.now().add(const Duration(days: 1));
  DateTime _endDate = DateTime.now().add(const Duration(days: 3));

  @override
  void dispose() {
    _reasonController.dispose();
    _destinationController.dispose();
    super.dispose();
  }

  void _showNewLeaveModal(BuildContext context, dynamic student) {
    final state = context.read<AppStateProvider>();
    final serverTypes = state.leaveTypes;
    int? selectedTypeId = serverTypes.isNotEmpty ? (serverTypes.first['id'] as num?)?.toInt() : null;
    if (serverTypes.isNotEmpty) {
      _selectedType = (serverTypes.first['name'] ?? _selectedType).toString();
    }
    bool submitting = false;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final isDark = Theme.of(context).brightness == Brightness.dark;
          final currentTypeObj = serverTypes.where((e) => (e['id'] as num?)?.toInt() == selectedTypeId).firstOrNull;
          final maxAllowedDays = (currentTypeObj != null ? (currentTypeObj['max_days'] as num?)?.toInt() : null) ?? 14;
          final selectedDays = _endDate.difference(_startDate).inDays + 1;
          final exceedsMax = selectedDays > maxAllowedDays || selectedDays < 1;

          return Container(
            padding: EdgeInsets.only(
              top: 20,
              left: 20,
              right: 20,
              bottom: MediaQuery.of(context).viewInsets.bottom + 20,
            ),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurface : Colors.white,
              borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Center(
                    child: Container(width: 40, height: 4, decoration: BoxDecoration(color: Colors.grey.shade400, borderRadius: BorderRadius.circular(2))),
                  ),
                  const SizedBox(height: 16),
                  Text('تقديم طلب إجازة سكنية جديدة', style: GoogleFonts.cairo(fontSize: 17, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(
                    'تُحال الإجازة لمدير الفرع للاعتماد وفق جدول أنواع الإجازات القياسي والحد الأقصى للأيام.',
                    style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
                  ),
                  const SizedBox(height: 16),

                  // نوع الإجازة من جدول LeaveType
                  Text('تصنيف الإجازة القياسي', style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  if (serverTypes.isNotEmpty)
                    DropdownButtonFormField<int>(
                      initialValue: selectedTypeId,
                      items: serverTypes.map((lt) {
                        final id = (lt['id'] as num).toInt();
                        return DropdownMenuItem<int>(
                          value: id,
                          child: Text(
                            '${lt['name']} (حد أقصى: ${lt['max_days']} يوم)',
                            style: GoogleFonts.cairo(fontSize: 13),
                          ),
                        );
                      }).toList(),
                      onChanged: (val) {
                        setModalState(() {
                          selectedTypeId = val;
                          final found = serverTypes.firstWhere((e) => (e['id'] as num).toInt() == val);
                          _selectedType = (found['name'] ?? '').toString();
                        });
                      },
                      decoration: const InputDecoration(contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
                    )
                  else
                    DropdownButtonFormField<String>(
                      initialValue: _selectedType,
                      items: AppConstants.leaveTypes.map((t) => DropdownMenuItem(value: t, child: Text(t, style: GoogleFonts.cairo(fontSize: 13)))).toList(),
                      onChanged: (val) => setModalState(() => _selectedType = val!),
                      decoration: const InputDecoration(contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
                    ),
                  const SizedBox(height: 14),

                  // تاريخ البدء والانتهاء
                  Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('تاريخ المغادرة', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                            const SizedBox(height: 6),
                            InkWell(
                              onTap: () async {
                                final d = await showDatePicker(
                                  context: context,
                                  initialDate: _startDate,
                                  firstDate: DateTime.now(),
                                  lastDate: DateTime.now().add(const Duration(days: 60)),
                                );
                                if (d != null) {
                                  setModalState(() {
                                    _startDate = d;
                                    // القاعدة 5: منع أخطاء التواريخ المعكوسة تلقائياً
                                    if (_endDate.isBefore(_startDate)) {
                                      _endDate = _startDate;
                                    }
                                  });
                                }
                              },
                              child: Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(
                                  border: Border.all(color: Colors.grey.shade300),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: Text(Formatters.formatDate(_startDate), style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('تاريخ العودة', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                            const SizedBox(height: 6),
                            InkWell(
                              onTap: () async {
                                final d = await showDatePicker(
                                  context: context,
                                  initialDate: _endDate,
                                  firstDate: _startDate,
                                  lastDate: DateTime.now().add(const Duration(days: 60)),
                                );
                                if (d != null) setModalState(() => _endDate = d);
                              },
                              child: Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(
                                  border: Border.all(color: Colors.grey.shade300),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: Text(Formatters.formatDate(_endDate), style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),

                  // القاعدة 3 و5: تغذية راجعة فورية للمدة المحسوبة ومنع تجاوز الحد الأقصى قبل الإرسال
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(
                      color: exceedsMax
                          ? AppTheme.crimson.withValues(alpha: 0.1)
                          : AppTheme.primaryGreen.withValues(alpha: 0.08),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(
                        color: exceedsMax ? AppTheme.crimson : AppTheme.primaryGreen.withValues(alpha: 0.35),
                      ),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          exceedsMax ? Icons.warning_amber_rounded : Icons.date_range,
                          size: 18,
                          color: exceedsMax ? AppTheme.crimson : AppTheme.primaryGreen,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            exceedsMax
                                ? 'المدة المحددة ($selectedDays يوم) تتجاوز الحد الأقصى المسموح ($maxAllowedDays يوم)؛ يرجى تقليص تاريخ العودة.'
                                : 'المدة المحسوبة: $selectedDays يوم (ضمن الحد المسموح: $maxAllowedDays يوم)',
                            style: GoogleFonts.cairo(
                              fontSize: 11.5,
                              fontWeight: FontWeight.bold,
                              color: exceedsMax ? AppTheme.crimson : AppTheme.primaryGreen,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 14),

                  CustomTextField(
                    label: 'عنوان ووجهة الإجازة',
                    hint: 'المدينة - الحي - اسم المستقبل أو ولي الأمر',
                    controller: _destinationController,
                    prefixIcon: Icons.location_on,
                  ),
                  const SizedBox(height: 12),

                  CustomTextField(
                    label: 'سبب الإجازة',
                    hint: 'اكتب سبب طلب الإجازة...',
                    controller: _reasonController,
                    prefixIcon: Icons.edit_note,
                  ),
                  const SizedBox(height: 20),

                  CustomButton(
                    text: 'إرسال طلب الإجازة لمدير الفرع',
                    icon: Icons.send,
                    isLoading: submitting,
                    onPressed: exceedsMax
                        ? null
                        : () async {
                      setModalState(() => submitting = true);
                      try {
                        await context.read<AppStateProvider>().submitLeaveRequestToServer(
                              leaveTypeId: selectedTypeId,
                              leaveType: _selectedType,
                              startDate: _startDate,
                              endDate: _endDate,
                              destination: _destinationController.text.trim().isEmpty
                                  ? 'محل الإقامة الدائم'
                                  : _destinationController.text.trim(),
                              reason: _reasonController.text.trim().isEmpty
                                  ? 'زيارة عائلية'
                                  : _reasonController.text.trim(),
                            );
                        _reasonController.clear();
                        _destinationController.clear();
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text('تم تسجيل طلب الإجازة في قاعدة البيانات وإرساله لمدير الفرع.', style: GoogleFonts.cairo()),
                              backgroundColor: AppTheme.success,
                            ),
                          );
                        }
                      } catch (e) {
                        setModalState(() => submitting = false);
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text(e.toString().replaceFirst('Exception: ', ''), style: GoogleFonts.cairo()),
                              backgroundColor: AppTheme.crimson,
                            ),
                          );
                        }
                      }
                    },
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final leaves = state.leaves;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('إدارة طلبات الإجازات'),
      ),
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: AppTheme.primaryGreen,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: Text('طلب إجازة جديد', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
        onPressed: () => _showNewLeaveModal(context, state.currentStudent),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primaryGreen.withOpacity(0.08),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.beach_access, color: AppTheme.primaryGreen, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'يتم تسجيل حالة "في إجازة" تلقائياً في كشف الحضور والغياب اليومي طوال فترة الإجازة المعتمدة من مدير الفرع دون الحاجة لتسجيل غياب.',
                      style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
            Text('سجل الإجازات والطلبات المقدمة', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: leaves.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 12),
              itemBuilder: (ctx, i) {
                final l = leaves[i];
                return GlassCard(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(l.leaveType, style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold)),
                          AppBadge(text: l.status),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text('المدة: ${l.totalDays} أيام (${Formatters.formatDate(l.startDate)} إلى ${Formatters.formatDate(l.endDate)})', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
                      Text('السبب: ${l.reason}', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.w600)),
                      Text('الوجهة: ${l.destinationAddress}', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                      if (l.approvedBy != null) ...[
                        const SizedBox(height: 6),
                        Text('جهة الاعتماد: ${l.approvedBy}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.primaryGreen, fontWeight: FontWeight.bold)),
                      ],
                      if (l.isPending && l.rawId != null) ...[
                        const SizedBox(height: 10),
                        Align(
                          alignment: AlignmentDirectional.centerEnd,
                          child: OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              foregroundColor: AppTheme.crimson,
                              side: const BorderSide(color: AppTheme.crimson),
                              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                              minimumSize: Size.zero,
                            ),
                            icon: const Icon(Icons.undo_rounded, size: 16),
                            label: Text('سحب وإلغاء الطلب', style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold)),
                            onPressed: () async {
                              final confirmed = await HciConfirmDialog.show(
                                context,
                                title: 'سحب طلب الإجازة المعلق',
                                message: 'هل تريد التراجع وسحب طلب الإجازة (${l.leaveType}) قبل البت الإداري فيه؟',
                                confirmLabel: 'تأكيد السحب',
                              );
                              if (!confirmed || !context.mounted) return;
                              try {
                                await context.read<AppStateProvider>().cancelPendingRequestOnServer('leave', l.rawId!);
                                if (context.mounted) {
                                  HciFeedback.info(context, 'تم سحب وإلغاء طلب الإجازة المعلق بنجاح.');
                                }
                              } catch (e) {
                                if (context.mounted) {
                                  HciFeedback.error(context, e.toString().replaceFirst('Exception: ', ''));
                                }
                              }
                            },
                          ),
                        ),
                      ],
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 80),
          ],
        ),
      ),
    );
  }
}
