import 'package:file_picker/file_picker.dart';

import 'api/api_exception.dart';
import 'models.dart';

const allowedAvatarExtensions = {'jpg', 'jpeg', 'png', 'webp'};
const maxAvatarBytes = 2 * 1024 * 1024;

/// Returns null when the person cancels the picker.
Future<({List<int> bytes, String name})?> pickSupportingFile() async {
  final file = await FilePicker.pickFile(
    type: FileType.custom,
    allowedExtensions: allowedAttachmentExtensions.toList(),
  );
  if (file == null) {
    return null;
  }
  final name = file.name;
  final extension = (file.extension ?? '').toLowerCase();
  if (!allowedAttachmentExtensions.contains(extension)) {
    throw ApiException('Allowed files are PDF, Word, JPEG, and PNG.');
  }
  final bytes = await file.readAsBytes();
  if (bytes.length > maxUploadBytes) {
    throw ApiException('The file must be 5 MB or smaller.');
  }
  return (bytes: bytes, name: name);
}

/// Returns null when the person cancels the picker.
Future<({List<int> bytes, String name})?> pickProfilePhoto() async {
  final file = await FilePicker.pickFile(
    type: FileType.custom,
    allowedExtensions: allowedAvatarExtensions.toList(),
  );
  if (file == null) {
    return null;
  }
  final name = file.name;
  final extension = (file.extension ?? '').toLowerCase();
  if (!allowedAvatarExtensions.contains(extension)) {
    throw ApiException('Use a JPEG, PNG, or WebP image.');
  }
  final bytes = await file.readAsBytes();
  if (bytes.length > maxAvatarBytes) {
    throw ApiException('Profile photo must be 2 MB or smaller.');
  }
  return (bytes: bytes, name: name);
}
