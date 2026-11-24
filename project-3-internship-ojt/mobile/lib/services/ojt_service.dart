import 'api_client.dart';

class OjtService {
  OjtService(this._api);

  final ApiClient _api;

  List<dynamic> _results(dynamic raw) {
    if (raw is Map && raw['results'] is List) return raw['results'] as List;
    if (raw is List) return raw;
    return const [];
  }

  Future<Map<String, dynamic>> dashboard() async {
    return await _api.get('dashboard/') as Map<String, dynamic>;
  }

  Future<List<dynamic>> placements() async =>
      _results(await _api.get('placements/'));

  Future<Map<String, dynamic>> placement(int id) async {
    return await _api.get('placements/$id/') as Map<String, dynamic>;
  }

  Future<List<dynamic>> attendance({String? status}) async {
    return _results(await _api.get('attendance/', query: {
      if (status != null) 'status': status,
    }));
  }

  Future<Map<String, dynamic>> timeIn({
    double? latitude,
    double? longitude,
    String locationLabel = '',
  }) async {
    return await _api.post('attendance/time-in/', body: {
      if (latitude != null) 'latitude': latitude.toStringAsFixed(6),
      if (longitude != null) 'longitude': longitude.toStringAsFixed(6),
      'location_label': locationLabel,
    }) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> timeOut(int id,
      {double? latitude, double? longitude}) async {
    return await _api.post('attendance/$id/time-out/', body: {
      if (latitude != null) 'latitude': latitude.toStringAsFixed(6),
      if (longitude != null) 'longitude': longitude.toStringAsFixed(6),
    }) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> reviewAttendance(int id, String status,
      {String notes = ''}) async {
    return await _api.post('attendance/$id/review/', body: {
      'status': status,
      'review_notes': notes,
    }) as Map<String, dynamic>;
  }

  Future<List<dynamic>> accomplishments({String? status}) async {
    return _results(await _api.get('accomplishments/', query: {
      if (status != null) 'status': status,
    }));
  }

  Future<Map<String, dynamic>> createAccomplishment({
    required int placementId,
    required String title,
    required String narrative,
    String? date,
    String? filePath,
    String? fileName,
  }) async {
    if (filePath != null) {
      return await _api.multipartPost(
        'accomplishments/',
        fields: {
          'placement': '$placementId',
          'title': title,
          'narrative': narrative,
          if (date != null) 'date': date,
        },
        fileField: 'attachment',
        filePath: filePath,
        fileName: fileName,
      ) as Map<String, dynamic>;
    }
    return await _api.post('accomplishments/', body: {
      'placement': placementId,
      'title': title,
      'narrative': narrative,
      if (date != null) 'date': date,
    }) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> reviewAccomplishment(
    int id,
    String status, {
    String notes = '',
  }) async {
    return await _api.post('accomplishments/$id/review/', body: {
      'status': status,
      'review_notes': notes,
    }) as Map<String, dynamic>;
  }

  Future<List<dynamic>> progress() async {
    final raw = await _api.get('reports/progress/');
    if (raw is List) return raw;
    return const [];
  }

  Future<List<dynamic>> notifications() async =>
      _results(await _api.get('notifications/'));

  Future<Map<String, dynamic>> submitEvaluation({
    required int placementId,
    required int technical,
    required int communication,
    required int professionalism,
    required int teamwork,
    required int adaptability,
    String comments = '',
    String recommendation = '',
  }) async {
    return await _api.post('evaluations/', body: {
      'placement': placementId,
      'technical_skills': technical,
      'communication': communication,
      'professionalism': professionalism,
      'teamwork': teamwork,
      'adaptability': adaptability,
      'comments': comments,
      'recommendation': recommendation,
    }) as Map<String, dynamic>;
  }

  Future<List<dynamic>> evaluations() async =>
      _results(await _api.get('evaluations/'));
}
