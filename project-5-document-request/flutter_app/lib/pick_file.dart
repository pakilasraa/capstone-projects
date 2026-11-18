import 'package:file_picker/file_picker.dart';

import 'api/api_exception.dart';
import 'models.dart';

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
