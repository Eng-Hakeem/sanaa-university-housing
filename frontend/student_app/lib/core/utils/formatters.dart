import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../theme/app_theme.dart';

class Formatters {
  static String formatCurrency(double amount) {
    final formatter = NumberFormat('#,###', 'ar');
    return '${formatter.format(amount)} ر.ي';
  }

  static String formatDate(DateTime? date) {
    if (date == null) return '--';
    return DateFormat('yyyy/MM/dd', 'ar').format(date);
  }

  static String formatDateTime(DateTime? dateTime) {
    if (dateTime == null) return '--';
    return DateFormat('yyyy/MM/dd - hh:mm a', 'ar').format(dateTime);
  }

  static Color getStatusColor(String status) {
    switch (status.toLowerCase()) {
      case 'approved':
      case 'معتمد':
      case 'مقبول':
      case 'مسددة':
      case 'لائق':
      case 'نشط':
      case 'مكتمل':
        return AppTheme.success;

      case 'pending':
      case 'قيد المراجعة':
      case 'بانتظار السداد':
      case 'تحت الإجراء':
      case 'مرشح':
      case 'مسودة':
        return AppTheme.warning;

      case 'rejected':
      case 'مرفوض':
      case 'غير لائق':
      case 'ملغي':
      case 'منتهية الصلاحية':
      case 'مخالفة':
        return AppTheme.crimson;

      case 'info':
      case 'مجدول':
      case 'في إجازة':
        return AppTheme.infoBlue;

      default:
        return AppTheme.lightTextSecondary;
    }
  }
}
