class AppUser {
  final int id;
  final String username;
  final String email;
  final String firstName;
  final String lastName;
  final String fullName;
  final String role;
  final String phone;
  final String studentId;
  final String course;
  final String yearLevel;

  AppUser({
    required this.id,
    required this.username,
    required this.email,
    required this.firstName,
    required this.lastName,
    required this.fullName,
    required this.role,
    required this.phone,
    required this.studentId,
    required this.course,
    required this.yearLevel,
  });

  factory AppUser.fromJson(Map<String, dynamic> json) {
    return AppUser(
      id: json['id'] as int,
      username: json['username'] as String? ?? '',
      email: json['email'] as String? ?? '',
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      fullName:
          json['full_name'] as String? ?? json['username'] as String? ?? '',
      role: json['role'] as String? ?? 'intern',
      phone: json['phone'] as String? ?? '',
      studentId: json['student_id'] as String? ?? '',
      course: json['course'] as String? ?? '',
      yearLevel: json['year_level'] as String? ?? '',
    );
  }

  bool get isIntern => role == 'intern';
  bool get isSupervisor => role == 'supervisor';
  bool get isCoordinator => role == 'coordinator' || role == 'admin';
}
