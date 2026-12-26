import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import '../theme/app_theme.dart';

/// Shneiderman's Golden Rules Shared HCI Toolkit:
/// - Rule 1 & 3: Unified, informative semantic feedback (HciFeedback)
/// - Rule 6 & 7: Reversible action confirmation keeping user in control (HciConfirmDialog)
/// - Rule 3 & 8: Recognition & one-tap reference code copy (HciCopyChip)
class HciFeedback {
  static void show(
    BuildContext context,
    String message, {
    Color backgroundColor = AppTheme.primaryGreen,
    IconData icon = Icons.check_circle_outline,
  }) {
    if (!context.mounted) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          backgroundColor: backgroundColor,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          content: Row(
            children: [
              Icon(icon, color: Colors.white, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  message,
                  style: GoogleFonts.cairo(
                    fontSize: 12.5,
                    fontWeight: FontWeight.w700,
                    color: Colors.white,
                  ),
                ),
              ),
            ],
          ),
        ),
      );
  }

  static void success(BuildContext context, String message) =>
      show(context, message, backgroundColor: AppTheme.success, icon: Icons.check_circle);

  static void error(BuildContext context, String message) =>
      show(context, message, backgroundColor: AppTheme.crimson, icon: Icons.error_outline);

  static void info(BuildContext context, String message) =>
      show(context, message, backgroundColor: AppTheme.primaryGreen, icon: Icons.info_outline);
}

class HciConfirmDialog {
  static Future<bool> show(
    BuildContext context, {
    required String title,
    required String message,
    String confirmLabel = 'تأكيد المتابعة',
    String cancelLabel = 'تراجع والبقاء',
    Color confirmColor = AppTheme.crimson,
  }) async {
    final result = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Row(
          children: [
            Icon(Icons.warning_amber_rounded, color: confirmColor, size: 24),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                title,
                style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
        content: Text(
          message,
          style: GoogleFonts.cairo(fontSize: 13, height: 1.5),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(
              cancelLabel,
              style: GoogleFonts.cairo(fontWeight: FontWeight.bold, color: AppTheme.lightTextSecondary),
            ),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: confirmColor,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(
              confirmLabel,
              style: GoogleFonts.cairo(fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );
    return result == true;
  }
}

class HciCopyChip extends StatelessWidget {
  final String code;
  final String? label;

  const HciCopyChip({super.key, required this.code, this.label});

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return InkWell(
      borderRadius: BorderRadius.circular(8),
      onTap: () async {
        await Clipboard.setData(ClipboardData(text: code));
        if (context.mounted) {
          HciFeedback.success(context, 'تم نسخ "$code" إلى الحافظة ✓');
        }
      },
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF1F5F9),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.copy_rounded, size: 14, color: AppTheme.primaryGreen),
            const SizedBox(width: 6),
            Flexible(
              child: Text(
                label != null ? '$label: $code' : code,
                style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold),
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
