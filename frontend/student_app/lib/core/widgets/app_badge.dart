import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../utils/formatters.dart';

class AppBadge extends StatelessWidget {
  final String text;
  final Color? color;
  final IconData? icon;
  final bool isFilled;

  const AppBadge({
    super.key,
    required this.text,
    this.color,
    this.icon,
    this.isFilled = false,
  });

  @override
  Widget build(BuildContext context) {
    final baseColor = color ?? Formatters.getStatusColor(text);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: isFilled ? baseColor : baseColor.withOpacity(0.12),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: isFilled ? Colors.transparent : baseColor.withOpacity(0.3),
          width: 1,
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 13, color: isFilled ? Colors.white : baseColor),
            const SizedBox(width: 4),
          ],
          Text(
            text,
            style: GoogleFonts.cairo(
              fontSize: 12,
              fontWeight: FontWeight.w700,
              color: isFilled ? Colors.white : baseColor,
            ),
          ),
        ],
      ),
    );
  }
}
