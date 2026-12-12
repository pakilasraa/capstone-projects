import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// OJT Monitor design tokens.
///
/// Mirrors `backend/static/ojt/valex-theme.css` (the web portal is the source of
/// truth). If a value changes there, change it here.
class AppColors {
  // Brand: muted dusty rose
  static const rose = Color(0xFFB48998);
  static const roseDeep = Color(0xFFA07888);
  static const blush = Color(0xFFF5E7EA);
  static const bannerFrom = Color(0xFFF8EFF2);
  static const bannerTo = Color(0xFFF2E2E7);
  static const activeBg = Color(0xFFE9CED5);
  static const activeText = Color(0xFF3A3842);

  // Surfaces and text
  static const background = Color(0xFFFAF8F9);
  static const backgroundSoft = Color(0xFFF7F3F5);
  static const surface = Color(0xFFFFFFFF);
  static const border = Color(0xFFE8E2E5);
  static const text = Color(0xFF35343B);
  static const muted = Color(0xFF85818A);
  static const track = Color(0xFFEFE9EB);
  static const chipBg = Color(0xFFFAF6F7);
  static const chipMutedBg = Color(0xFFF4F2F3);

  // Charcoal navigation (web sidebar)
  static const charcoalTop = Color(0xFF77737D);
  static const charcoalMid = Color(0xFF66636D);
  static const charcoalBottom = Color(0xFF4F4D58);
  static const navText = Color(0xFFF8F5F6);

  // Semantic: each has foreground, background, and border like the web badges
  static const success = Color(0xFF4F7A5C);
  static const successBg = Color(0xFFEEF5F0);
  static const successBorder = Color(0xFFC9DECE);

  static const warning = Color(0xFF9A6B2F);
  static const warningBg = Color(0xFFF7F0E6);
  static const warningBorder = Color(0xFFEAD9BC);

  static const danger = Color(0xFFA85A5A);
  static const dangerBg = Color(0xFFF8ECEC);
  static const dangerBorder = Color(0xFFE5C9C9);
  static const dangerOutline = Color(0xFFE8CFCF);

  static const info = Color(0xFF6B7C8F);
  static const infoBg = Color(0xFFEEF1F4);
  static const infoBorder = Color(0xFFCDD5DE);
}

class AppRadius {
  static const double card = 16;
  static const double control = 10;
  static const double chip = 8;
}

class AppShadows {
  /// `--ojt-shadow`
  static const card = [
    BoxShadow(color: Color(0x0D35343B), blurRadius: 20, offset: Offset(0, 6)),
  ];

  /// `--ojt-shadow-sm`
  static const soft = [
    BoxShadow(color: Color(0x0A35343B), blurRadius: 8, offset: Offset(0, 2)),
  ];
}

class AppGradients {
  /// Page background.
  static const page = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [AppColors.background, AppColors.backgroundSoft],
  );

  /// Soft summary banner.
  static const banner = LinearGradient(
    begin: Alignment(-1, -0.3),
    end: Alignment(1, 0.3),
    colors: [AppColors.bannerFrom, AppColors.bannerTo],
  );

  /// Charcoal sidebar gradient, used for the bottom navigation.
  static const nav = LinearGradient(
    begin: Alignment(-0.4, -1),
    end: Alignment(0.4, 1),
    colors: [
      AppColors.charcoalTop,
      AppColors.charcoalMid,
      AppColors.charcoalBottom
    ],
    stops: [0, 0.48, 1],
  );
}

class AppButtons {
  /// Web `.ti-btn-outline-danger`, used for Reject.
  static final ButtonStyle dangerOutline = OutlinedButton.styleFrom(
    foregroundColor: AppColors.danger,
    backgroundColor: Colors.white,
    side: const BorderSide(color: AppColors.dangerOutline),
  );
}

class AppTheme {
  static ThemeData light() {
    const scheme = ColorScheme.light(
      primary: AppColors.rose,
      onPrimary: Colors.white,
      secondary: AppColors.roseDeep,
      onSecondary: Colors.white,
      surface: AppColors.surface,
      onSurface: AppColors.text,
      error: AppColors.danger,
      onError: Colors.white,
      outline: AppColors.border,
      surfaceTint: Colors.transparent,
    );

    final base = ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: AppColors.background,
      splashFactory: InkRipple.splashFactory,
    );

    final text = GoogleFonts.interTextTheme(base.textTheme).apply(
      bodyColor: AppColors.text,
      displayColor: AppColors.text,
    );

    final inter = GoogleFonts.inter;
    final controlShape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(AppRadius.control),
    );

    OutlineInputBorder fieldBorder(Color color, [double width = 1]) =>
        OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadius.control),
          borderSide: BorderSide(color: color, width: width),
        );

    return base.copyWith(
      textTheme: text,
      appBarTheme: AppBarTheme(
        backgroundColor: AppColors.surface,
        foregroundColor: AppColors.text,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: inter(
          color: AppColors.text,
          fontSize: 17,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
        iconTheme: const IconThemeData(color: AppColors.muted),
      ),
      cardTheme: CardThemeData(
        color: AppColors.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.card),
          side: const BorderSide(color: AppColors.border),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: ButtonStyle(
          backgroundColor: WidgetStateProperty.resolveWith((states) {
            if (states.contains(WidgetState.disabled)) {
              return AppColors.rose.withValues(alpha: 0.45);
            }
            if (states.contains(WidgetState.pressed) ||
                states.contains(WidgetState.hovered)) {
              return AppColors.roseDeep;
            }
            return AppColors.rose;
          }),
          foregroundColor: const WidgetStatePropertyAll(Colors.white),
          minimumSize: const WidgetStatePropertyAll(Size(48, 48)),
          padding: const WidgetStatePropertyAll(
              EdgeInsets.symmetric(horizontal: 20)),
          shape: WidgetStatePropertyAll(controlShape),
          elevation: const WidgetStatePropertyAll(0),
          textStyle: WidgetStatePropertyAll(
            inter(fontWeight: FontWeight.w700, fontSize: 14.5),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: ButtonStyle(
          backgroundColor: const WidgetStatePropertyAll(Colors.white),
          foregroundColor: WidgetStateProperty.resolveWith((states) {
            return states.contains(WidgetState.disabled)
                ? AppColors.muted.withValues(alpha: 0.6)
                : AppColors.text;
          }),
          overlayColor:
              WidgetStatePropertyAll(AppColors.blush.withValues(alpha: 0.7)),
          minimumSize: const WidgetStatePropertyAll(Size(48, 48)),
          padding: const WidgetStatePropertyAll(
              EdgeInsets.symmetric(horizontal: 20)),
          side:
              const WidgetStatePropertyAll(BorderSide(color: AppColors.border)),
          shape: WidgetStatePropertyAll(controlShape),
          textStyle: WidgetStatePropertyAll(
            inter(fontWeight: FontWeight.w600, fontSize: 14.5),
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: AppColors.roseDeep,
          textStyle: inter(fontWeight: FontWeight.w600),
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(foregroundColor: AppColors.muted),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        labelStyle: const TextStyle(color: AppColors.muted, fontSize: 14),
        floatingLabelStyle: const TextStyle(
          color: AppColors.roseDeep,
          fontWeight: FontWeight.w600,
        ),
        hintStyle: const TextStyle(color: AppColors.muted),
        prefixIconColor: AppColors.muted,
        suffixIconColor: AppColors.muted,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 14, vertical: 15),
        border: fieldBorder(AppColors.border),
        enabledBorder: fieldBorder(AppColors.border),
        focusedBorder: fieldBorder(AppColors.rose, 1.6),
        errorBorder: fieldBorder(AppColors.danger),
        focusedErrorBorder: fieldBorder(AppColors.danger, 1.6),
        errorStyle: const TextStyle(color: AppColors.danger),
      ),
      dropdownMenuTheme: DropdownMenuThemeData(
        menuStyle: MenuStyle(
          backgroundColor: const WidgetStatePropertyAll(Colors.white),
          surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
          shape: WidgetStatePropertyAll(controlShape),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: Colors.transparent,
        surfaceTintColor: Colors.transparent,
        shadowColor: Colors.transparent,
        indicatorColor: AppColors.activeBg,
        indicatorShape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
        ),
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        labelPadding: const EdgeInsets.only(top: 2),
        elevation: 0,
        height: 68,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return inter(
            fontSize: 10,
            height: 1.0,
            letterSpacing: -0.1,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected
                ? AppColors.navText
                : AppColors.navText.withValues(alpha: 0.62),
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(
            color: selected
                ? AppColors.activeText
                : AppColors.navText.withValues(alpha: 0.85),
            size: 22,
          );
        }),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: AppColors.charcoalBottom,
        contentTextStyle: inter(color: Colors.white, fontSize: 13.5),
        shape: controlShape,
      ),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.rose,
        linearTrackColor: AppColors.track,
        circularTrackColor: AppColors.track,
      ),
      sliderTheme: SliderThemeData(
        activeTrackColor: AppColors.rose,
        thumbColor: AppColors.rose,
        inactiveTrackColor: AppColors.track,
        valueIndicatorColor: AppColors.roseDeep,
        overlayColor: AppColors.rose.withValues(alpha: 0.18),
      ),
      segmentedButtonTheme: SegmentedButtonThemeData(
        style: ButtonStyle(
          backgroundColor: WidgetStateProperty.resolveWith(
            (states) => states.contains(WidgetState.selected)
                ? AppColors.blush
                : Colors.white,
          ),
          foregroundColor: WidgetStateProperty.resolveWith(
            (states) => states.contains(WidgetState.selected)
                ? AppColors.activeText
                : AppColors.muted,
          ),
          side:
              const WidgetStatePropertyAll(BorderSide(color: AppColors.border)),
          shape: WidgetStatePropertyAll(controlShape),
          minimumSize: const WidgetStatePropertyAll(Size(48, 44)),
          textStyle: WidgetStatePropertyAll(
            inter(fontWeight: FontWeight.w600, fontSize: 14),
          ),
        ),
      ),
      dividerTheme: const DividerThemeData(color: AppColors.border, space: 1),
    );
  }
}

/// Foreground, background, and border for a status badge (web `.status-*`).
class StatusStyle {
  const StatusStyle(this.fg, this.bg, this.border);

  final Color fg;
  final Color bg;
  final Color border;
}

StatusStyle statusStyle(String status) {
  switch (status.toLowerCase()) {
    case 'pending':
    case 'draft':
      return const StatusStyle(
          AppColors.warning, AppColors.warningBg, AppColors.warningBorder);
    case 'approved':
    case 'active':
    case 'completed':
      return const StatusStyle(
          AppColors.success, AppColors.successBg, AppColors.successBorder);
    case 'rejected':
    case 'cancelled':
    case 'terminated':
    case 'inactive':
      return const StatusStyle(
          AppColors.danger, AppColors.dangerBg, AppColors.dangerBorder);
    case 'assigned':
      return const StatusStyle(
          AppColors.info, AppColors.infoBg, AppColors.infoBorder);
    default:
      return const StatusStyle(
          AppColors.muted, AppColors.chipMutedBg, AppColors.border);
  }
}

Color statusColor(String status) => statusStyle(status).fg;
