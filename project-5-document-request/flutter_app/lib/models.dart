/// People and records returned by the document-request API.
const allowedAttachmentExtensions = {'pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx'};
const maxUploadBytes = 5 * 1024 * 1024;

class StudentProfile {
  const StudentProfile({
    required this.studentNumber,
    required this.program,
    required this.yearLevel,
    required this.contactNumber,
  });

  final String studentNumber;
  final String program;
  final String yearLevel;
  final String contactNumber;

  factory StudentProfile.fromJson(Map<String, dynamic> json) {
    return StudentProfile(
      studentNumber: json['student_number'] as String? ?? '',
      program: json['program'] as String? ?? '',
      yearLevel: json['year_level'] as String? ?? '',
      contactNumber: json['contact_number'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
        'student_number': studentNumber,
        'program': program,
        'year_level': yearLevel,
        'contact_number': contactNumber,
      };
}

class StaffMember {
  const StaffMember({
    required this.id,
    required this.username,
    required this.firstName,
    required this.lastName,
    required this.role,
  });

  final int id;
  final String username;
  final String firstName;
  final String lastName;
  final String role;

  String get displayName {
    final name = '$firstName $lastName'.trim();
    return name.isEmpty ? username : '$name ($username)';
  }

  factory StaffMember.fromJson(Map<String, dynamic> json) {
    return StaffMember(
      id: json['id'] as int,
      username: json['username'] as String? ?? '',
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      role: json['role'] as String? ?? '',
    );
  }
}

class AppUser {
  const AppUser({
    required this.id,
    required this.username,
    required this.firstName,
    required this.lastName,
    required this.role,
    this.email = '',
    this.photoUrl,
    this.profile,
  });

  final int id;
  final String username;
  final String firstName;
  final String lastName;
  final String role;
  final String email;
  final String? photoUrl;
  final StudentProfile? profile;

  bool get isStudent => role == 'student';
  bool get isRecordsPersonnel => role == 'records_personnel';
  bool get isAdministrator => role == 'administrator';
  bool get canProcessRequests => isRecordsPersonnel || isAdministrator;
  bool get hasPhoto => photoUrl != null && photoUrl!.trim().isNotEmpty;

  String get displayName {
    final name = '$firstName $lastName'.trim();
    return name.isEmpty ? username : name;
  }

  AppUser copyWith({
    String? photoUrl,
    bool clearPhoto = false,
    StudentProfile? profile,
  }) {
    return AppUser(
      id: id,
      username: username,
      firstName: firstName,
      lastName: lastName,
      role: role,
      email: email,
      photoUrl: clearPhoto ? null : (photoUrl ?? this.photoUrl),
      profile: profile ?? this.profile,
    );
  }

  factory AppUser.fromJson(Map<String, dynamic> json) {
    final profile = json['student_profile'];
    final photo = json['photo_url'];
    return AppUser(
      id: json['id'] as int,
      username: json['username'] as String? ?? '',
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      role: json['role'] as String? ?? '',
      email: json['email'] as String? ?? '',
      photoUrl: photo is String && photo.trim().isNotEmpty ? photo.trim() : null,
      profile: profile is Map<String, dynamic> ? StudentProfile.fromJson(profile) : null,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'username': username,
        'first_name': firstName,
        'last_name': lastName,
        'role': role,
        'email': email,
        'photo_url': photoUrl,
        'student_profile': profile?.toJson(),
      };
}

class DocumentRequirement {
  const DocumentRequirement({
    required this.id,
    required this.description,
    required this.isMandatory,
  });

  final int id;
  final String description;
  final bool isMandatory;

  factory DocumentRequirement.fromJson(Map<String, dynamic> json) {
    return DocumentRequirement(
      id: json['id'] as int,
      description: json['description'] as String? ?? '',
      isMandatory: json['is_mandatory'] as bool? ?? false,
    );
  }
}

class DocumentType {
  const DocumentType({
    required this.id,
    required this.code,
    required this.name,
    required this.description,
    required this.guidelines,
    required this.requirements,
  });

  final int id;
  final String code;
  final String name;
  final String description;
  final String guidelines;
  final List<DocumentRequirement> requirements;

  factory DocumentType.fromJson(Map<String, dynamic> json) {
    final raw = json['requirements'];
    return DocumentType(
      id: json['id'] as int,
      code: json['code'] as String? ?? '',
      name: json['name'] as String? ?? '',
      description: json['description'] as String? ?? '',
      guidelines: json['guidelines'] as String? ?? '',
      requirements: raw is List
          ? raw
              .whereType<Map<String, dynamic>>()
              .map(DocumentRequirement.fromJson)
              .toList()
          : const [],
    );
  }
}

class RequestSummary {
  const RequestSummary({
    required this.id,
    required this.requestNumber,
    required this.documentTypeName,
    required this.copies,
    required this.purpose,
    required this.status,
    required this.statusLabel,
    required this.studentUsername,
    required this.submittedAt,
  });

  final int id;
  final String requestNumber;
  final String documentTypeName;
  final int copies;
  final String purpose;
  final String status;
  final String statusLabel;
  final String studentUsername;
  final DateTime submittedAt;

  factory RequestSummary.fromJson(Map<String, dynamic> json) {
    return RequestSummary(
      id: json['id'] as int,
      requestNumber: json['request_number'] as String? ?? '',
      documentTypeName: json['document_type_name'] as String? ?? '',
      copies: json['copies'] as int? ?? 1,
      purpose: json['purpose'] as String? ?? '',
      status: json['status'] as String? ?? '',
      statusLabel: json['status_label'] as String? ?? '',
      studentUsername: json['student_username'] as String? ?? '',
      submittedAt: DateTime.parse(json['submitted_at'] as String),
    );
  }
}

class RequestAttachment {
  const RequestAttachment({
    required this.id,
    required this.file,
    required this.originalName,
    required this.uploadedAt,
    this.requirementId,
    this.requirementDescription,
  });

  final int id;
  final String file;
  final String originalName;
  final DateTime uploadedAt;
  final int? requirementId;
  final String? requirementDescription;

  factory RequestAttachment.fromJson(Map<String, dynamic> json) {
    return RequestAttachment(
      id: json['id'] as int,
      file: json['file'] as String? ?? '',
      originalName: json['original_name'] as String? ?? 'Attachment',
      uploadedAt: DateTime.parse(json['uploaded_at'] as String),
      requirementId: json['requirement_id'] as int?,
      requirementDescription: json['requirement_description'] as String?,
    );
  }
}

class WorkflowEvent {
  const WorkflowEvent({
    required this.action,
    required this.fromStatus,
    required this.toStatus,
    required this.notes,
    required this.actorUsername,
    required this.createdAt,
  });

  final String action;
  final String fromStatus;
  final String toStatus;
  final String notes;
  final String actorUsername;
  final DateTime createdAt;

  factory WorkflowEvent.fromJson(Map<String, dynamic> json) {
    return WorkflowEvent(
      action: json['action'] as String? ?? '',
      fromStatus: json['from_status'] as String? ?? '',
      toStatus: json['to_status'] as String? ?? '',
      notes: json['notes'] as String? ?? '',
      actorUsername: json['actor_username'] as String? ?? '',
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
}

class ReleaseInfo {
  const ReleaseInfo({
    required this.releasedAt,
    required this.recipientName,
    required this.deliveryMethodLabel,
    required this.instructions,
  });

  final DateTime releasedAt;
  final String recipientName;
  final String deliveryMethodLabel;
  final String instructions;

  factory ReleaseInfo.fromJson(Map<String, dynamic> json) {
    return ReleaseInfo(
      releasedAt: DateTime.parse(json['released_at'] as String),
      recipientName: json['recipient_name'] as String? ?? '',
      deliveryMethodLabel: json['delivery_method_label'] as String? ?? '',
      instructions: json['instructions'] as String? ?? '',
    );
  }
}

class DocumentRequestDetail extends RequestSummary {
  const DocumentRequestDetail({
    required super.id,
    required super.requestNumber,
    required super.documentTypeName,
    required super.copies,
    required super.purpose,
    required super.status,
    required super.statusLabel,
    required super.studentUsername,
    required super.submittedAt,
    required this.rejectionReason,
    required this.assignedToUsername,
    required this.attachments,
    required this.events,
    required this.release,
    required this.documentType,
    required this.canEditAttachments,
  });

  final String rejectionReason;
  final String? assignedToUsername;
  final List<RequestAttachment> attachments;
  final List<WorkflowEvent> events;
  final ReleaseInfo? release;
  final DocumentType? documentType;
  final bool canEditAttachments;

  bool get canAddFiles => canEditAttachments;

  factory DocumentRequestDetail.fromJson(Map<String, dynamic> json) {
    final summary = RequestSummary.fromJson(json);
    final type = json['document_type_detail'];
    final release = json['release'];
    final attachments = json['attachments'];
    final events = json['events'];
    final canEdit = json['can_edit_attachments'];
    return DocumentRequestDetail(
      id: summary.id,
      requestNumber: summary.requestNumber,
      documentTypeName: summary.documentTypeName,
      copies: summary.copies,
      purpose: summary.purpose,
      status: summary.status,
      statusLabel: summary.statusLabel,
      studentUsername: summary.studentUsername,
      submittedAt: summary.submittedAt,
      rejectionReason: json['rejection_reason'] as String? ?? '',
      assignedToUsername: json['assigned_to_username'] as String?,
      documentType: type is Map<String, dynamic> ? DocumentType.fromJson(type) : null,
      release: release is Map<String, dynamic> ? ReleaseInfo.fromJson(release) : null,
      attachments: attachments is List
          ? attachments.whereType<Map<String, dynamic>>().map(RequestAttachment.fromJson).toList()
          : const [],
      events: events is List
          ? events.whereType<Map<String, dynamic>>().map(WorkflowEvent.fromJson).toList()
          : const [],
      canEditAttachments: canEdit is bool
          ? canEdit
          : summary.status == 'submitted' || summary.status == 'under_verification',
    );
  }
}

class AppNotification {
  const AppNotification({
    required this.id,
    required this.title,
    required this.message,
    required this.isRead,
    required this.requestId,
    required this.requestNumber,
    required this.createdAt,
    this.kind = '',
  });

  final int id;
  final String title;
  final String message;
  final bool isRead;
  final int? requestId;
  final String? requestNumber;
  final DateTime createdAt;
  final String kind;

  factory AppNotification.fromJson(Map<String, dynamic> json) {
    return AppNotification(
      id: json['id'] as int,
      title: json['title'] as String? ?? '',
      message: json['message'] as String? ?? '',
      isRead: json['is_read'] as bool? ?? false,
      requestId: json['request'] as int?,
      requestNumber: json['request_number'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
      kind: json['kind'] as String? ?? '',
    );
  }
}

/// The one forward step the server allows from each status.
/// Rejection is separate and only allowed during verification.
/// Release is a form, not a plain status button.
const forwardStatus = <String, ({String status, String label})>{
  'submitted': (status: 'under_verification', label: 'Start verification'),
  'under_verification': (status: 'for_processing', label: 'Accept for processing'),
  'for_processing': (status: 'ready_for_release', label: 'Mark ready for release'),
};

String formatWhen(DateTime value) {
  final local = value.toLocal();
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  final hour = local.hour % 12 == 0 ? 12 : local.hour % 12;
  final minute = local.minute.toString().padLeft(2, '0');
  final suffix = local.hour >= 12 ? 'PM' : 'AM';
  return '${months[local.month - 1]} ${local.day}, ${local.year}, $hour:$minute $suffix';
}

DateTime _dateOnly(DateTime value) => DateTime(value.year, value.month, value.day);

/// Groups notifications into Today / Yesterday / Earlier by local date.
String notificationGroupLabel(DateTime createdAt, {DateTime? now}) {
  final local = createdAt.toLocal();
  final today = _dateOnly((now ?? DateTime.now()).toLocal());
  final day = _dateOnly(local);
  if (day == today) {
    return 'Today';
  }
  if (day == today.subtract(const Duration(days: 1))) {
    return 'Yesterday';
  }
  return 'Earlier';
}

String resolveFileUrl(String baseUrl, String file) {
  if (file.startsWith('http://') || file.startsWith('https://')) {
    return file;
  }
  final root = baseUrl.endsWith('/') ? baseUrl.substring(0, baseUrl.length - 1) : baseUrl;
  if (file.startsWith('/')) {
    return '$root$file';
  }
  return '$root/$file';
}
