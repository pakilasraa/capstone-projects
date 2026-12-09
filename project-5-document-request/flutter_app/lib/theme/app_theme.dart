import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Shared Project 5 palette — mirrors web `valex-navy.css` tokens.
class AppColors {
  static const navy = Color(0xFF102A43);
  static const navyDeep = Color(0xFF0B1F36);
  static const navyMid = Color(0xFF1D4E89);
  static const royal = Color(0xFF1D4E89);
  static const accent = Color(0xFF3B82C4);
  static const softBlue = Color(0xFFE8F1FA);
  static const lightBlue = Color(0xFFD7E6F5);
  static const teal = Color(0xFF269C91);
  static const softTeal = Color(0xFFE5F4F1);
  static const gold = Color(0xFFD9A441);
  static const softGold = Color(0xFFFFF4DD);
  static const background = Color(0xFFF4F7FB);
  static const surface = Color(0xFFFFFFFF);
  static const text = Color(0xFF172B4D);
  static const muted = Color(0xFF64748B);
  static const line = Color(0xFFE2E8F0);
  static const success = Color(0xFF238B65);
  static const warning = Color(0xFFD9A441);
  static const error = Color(0xFFD9534F);
  static const info = Color(0xFF3B82C4);
  static const processing = Color(0xFF269C91);
  static const ready = Color(0xFF1D4E89);
}

class AppGradients {
  static const primary = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [AppColors.navyDeep, AppColors.navy, AppColors.navyMid],
  );

  static const secondary = LinearGradient(
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
    colors: [AppColors.navyMid, AppColors.accent],
  );

  static const soft = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [AppColors.softBlue, AppColors.softTeal],
  );

  static const teal = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF1F8A82), AppColors.teal],
  );
}

class AppTheme {
  static ThemeData light() {
    final base = ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: AppColors.navy,
        primary: AppColors.navy,
        onPrimary: Colors.white,
        secondary: AppColors.teal,
        surface: AppColors.surface,
        error: AppColors.error,
      ),
      scaffoldBackgroundColor: AppColors.background,
    );
    final text = GoogleFonts.plusJakartaSansTextTheme(base.textTheme).apply(
      bodyColor: AppColors.text,
      displayColor: AppColors.navy,
    );
    return base.copyWith(
      textTheme: text,
      appBarTheme: AppBarTheme(
        backgroundColor: AppColors.background,
        foregroundColor: AppColors.navy,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.plusJakartaSans(
          color: AppColors.navy,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
      ),
      cardTheme: CardThemeData(
        color: AppColors.surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: AppColors.line),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.navy,
          foregroundColor: Colors.white,
          minimumSize: const Size(48, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: GoogleFonts.plusJakartaSans(fontWeight: FontWeight.w700),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.navy,
          minimumSize: const Size(48, 48),
          side: const BorderSide(color: AppColors.line),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(foregroundColor: AppColors.navyMid),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: AppColors.softBlue,
        selectedColor: AppColors.navy,
        labelStyle: GoogleFonts.plusJakartaSans(
          fontWeight: FontWeight.w700,
          fontSize: 12,
          color: AppColors.navy,
        ),
        secondaryLabelStyle: GoogleFonts.plusJakartaSans(
          fontWeight: FontWeight.w700,
          fontSize: 12,
          color: Colors.white,
        ),
        side: BorderSide.none,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        labelStyle: const TextStyle(color: AppColors.muted),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.line),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.line),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.accent, width: 1.5),
        ),
      ),
      dividerTheme: const DividerThemeData(color: AppColors.line, space: 1),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: AppColors.navy,
        foregroundColor: Colors.white,
        elevation: 3,
        extendedPadding: const EdgeInsets.symmetric(horizontal: 18),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: AppColors.navyDeep,
        contentTextStyle: GoogleFonts.plusJakartaSans(color: Colors.white),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}

Color statusColor(String status) {
  switch (status) {
    case 'submitted':
      return AppColors.accent;
    case 'under_verification':
      return AppColors.gold;
    case 'for_processing':
      return AppColors.teal;
    case 'ready_for_release':
      return AppColors.ready;
    case 'released':
      return AppColors.success;
    case 'rejected':
      return AppColors.error;
    default:
      return AppColors.navy;
  }
}

Color statusSoftBackground(String status) {
  switch (status) {
    case 'submitted':
      return AppColors.softBlue;
    case 'under_verification':
      return AppColors.softGold;
    case 'for_processing':
      return AppColors.softTeal;
    case 'ready_for_release':
      return const Color(0xFFE8F0F8);
    case 'released':
      return const Color(0xFFE8F7F1);
    case 'rejected':
      return const Color(0xFFFEF2F2);
    default:
      return statusColor(status).withValues(alpha: 0.12);
  }
}

/// Infer a status-like tone from notification title/kind for icon styling.
String notificationTone({required String kind, required String title}) {
  final lower = '${kind.toLowerCase()} ${title.toLowerCase()}';
  if (lower.contains('reject')) return 'rejected';
  if (lower.contains('released') || lower.contains('release')) return 'released';
  if (lower.contains('ready')) return 'ready_for_release';
  if (lower.contains('processing')) return 'for_processing';
  if (lower.contains('verification') || lower.contains('verif')) return 'under_verification';
  if (lower.contains('assign')) return 'submitted';
  if (lower.contains('submitted') || lower.contains('submit')) return 'submitted';
  return 'submitted';
}

IconData notificationIconForTone(String tone) {
  switch (tone) {
    case 'rejected':
      return Icons.cancel_outlined;
    case 'released':
      return Icons.check_circle_outline;
    case 'ready_for_release':
      return Icons.inventory_2_outlined;
    case 'for_processing':
      return Icons.settings_outlined;
    case 'under_verification':
      return Icons.search_outlined;
    default:
      return Icons.description_outlined;
  }
}

/// UI filter chips mapped to backend status codes. Empty code = All.
const requestStatusFilters = <({String code, String label})>[
  (code: '', label: 'All'),
  (code: 'submitted', label: 'Submitted'),
  (code: 'under_verification', label: 'Under Verification'),
  (code: 'for_processing', label: 'For Processing'),
  (code: 'ready_for_release', label: 'Ready for Release'),
  (code: 'released', label: 'Released'),
  (code: 'rejected', label: 'Rejected'),
];
