import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../pick_file.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import '../widgets/ui_kit.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key, required this.session});

  final Session session;

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  bool _busy = false;

  Session get session => widget.session;

  Future<void> _changePhoto() async {
    if (_busy) {
      return;
    }
    try {
      final picked = await pickProfilePhoto();
      if (picked == null || !mounted) {
        return;
      }
      setState(() => _busy = true);
      await session.updateProfilePhoto(bytes: picked.bytes, filename: picked.name);
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Profile photo updated.')),
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    } catch (_) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not update the profile photo.')),
      );
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  Future<void> _removePhoto() async {
    if (_busy || !(session.user?.hasPhoto ?? false)) {
      return;
    }
    final ok = await confirmAction(
      context,
      title: 'Remove photo?',
      message: 'Your profile will show initials again.',
      confirmLabel: 'Remove',
      destructive: true,
    );
    if (!ok) {
      return;
    }
    setState(() => _busy = true);
    try {
      await session.removeProfilePhoto();
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Profile photo removed.')),
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  Future<void> _showPhotoActions() async {
    final hasPhoto = session.user?.hasPhoto ?? false;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (context) {
        return SafeArea(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                leading: const Icon(Icons.photo_library_outlined, color: AppColors.navy),
                title: Text(hasPhoto ? 'Change photo' : 'Add photo'),
                onTap: () {
                  Navigator.pop(context);
                  _changePhoto();
                },
              ),
              if (hasPhoto)
                ListTile(
                  leading: const Icon(Icons.delete_outline, color: AppColors.error),
                  title: const Text('Remove photo'),
                  onTap: () {
                    Navigator.pop(context);
                    _removePhoto();
                  },
                ),
              ListTile(
                leading: const Icon(Icons.close, color: AppColors.muted),
                title: const Text('Cancel'),
                onTap: () => Navigator.pop(context),
              ),
            ],
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: session,
      builder: (context, _) {
        final user = session.user!;
        final profile = user.profile;
        final role = user.isStudent
            ? 'Student'
            : user.isAdministrator
                ? 'Administrator'
                : 'Records personnel';

        return Scaffold(
          appBar: AppBar(title: const Text('Profile')),
          body: ListView(
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
            children: [
              Container(
                padding: const EdgeInsets.fromLTRB(18, 20, 18, 20),
                decoration: BoxDecoration(
                  gradient: AppGradients.primary,
                  borderRadius: BorderRadius.circular(18),
                ),
                child: Row(
                  children: [
                    Stack(
                      clipBehavior: Clip.none,
                      children: [
                        Material(
                          color: Colors.transparent,
                          child: InkWell(
                            onTap: _busy ? null : _showPhotoActions,
                            customBorder: const CircleBorder(),
                            child: Ink(
                              width: 72,
                              height: 72,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: Colors.white.withValues(alpha: 0.18),
                                border: Border.all(color: Colors.white.withValues(alpha: 0.35)),
                                image: user.hasPhoto
                                    ? DecorationImage(
                                        image: NetworkImage(user.photoUrl!),
                                        fit: BoxFit.cover,
                                      )
                                    : null,
                              ),
                              child: user.hasPhoto
                                  ? null
                                  : Center(
                                      child: Text(
                                        initialsFor(user.displayName),
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontWeight: FontWeight.w800,
                                          fontSize: 22,
                                        ),
                                      ),
                                    ),
                            ),
                          ),
                        ),
                        Positioned(
                          right: -2,
                          bottom: -2,
                          child: Material(
                            color: Colors.white,
                            shape: const CircleBorder(),
                            elevation: 1,
                            child: InkWell(
                              customBorder: const CircleBorder(),
                              onTap: _busy ? null : _showPhotoActions,
                              child: SizedBox(
                                width: 28,
                                height: 28,
                                child: _busy
                                    ? const Padding(
                                        padding: EdgeInsets.all(6),
                                        child: CircularProgressIndicator(strokeWidth: 2),
                                      )
                                    : const Icon(Icons.camera_alt_outlined, size: 15, color: AppColors.navy),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            user.displayName,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.w800,
                              fontSize: 20,
                              height: 1.2,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            decoration: BoxDecoration(
                              color: Colors.white.withValues(alpha: 0.16),
                              borderRadius: BorderRadius.circular(999),
                            ),
                            child: Text(
                              role,
                              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600, fontSize: 12),
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            user.hasPhoto ? 'Tap photo to change or remove' : 'Tap photo to add a profile picture',
                            style: TextStyle(color: Colors.white.withValues(alpha: 0.78), fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              SectionCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Account information',
                      style: TextStyle(color: AppColors.navy, fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 10),
                    _ProfileRow(icon: Icons.alternate_email, label: 'Username', value: user.username),
                    if (profile != null) ...[
                      _ProfileRow(icon: Icons.badge_outlined, label: 'Student number', value: profile.studentNumber),
                      _ProfileRow(icon: Icons.school_outlined, label: 'Program', value: profile.program),
                      _ProfileRow(icon: Icons.timeline_outlined, label: 'Year level', value: profile.yearLevel),
                      _ProfileRow(icon: Icons.phone_outlined, label: 'Contact', value: profile.contactNumber),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 12),
              Theme(
                data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                child: SectionCard(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  child: ExpansionTile(
                    tilePadding: const EdgeInsets.symmetric(horizontal: 8),
                    childrenPadding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
                    title: const Text(
                      'Advanced settings',
                      style: TextStyle(color: AppColors.navy, fontWeight: FontWeight.w700, fontSize: 14),
                    ),
                    subtitle: const Text(
                      'Connection details for this device',
                      style: TextStyle(color: AppColors.muted, fontSize: 12),
                    ),
                    children: [
                      _ProfileRow(icon: Icons.dns_outlined, label: 'Server', value: session.baseUrl),
                      const Text(
                        'Change the server address from the sign-in Connection Settings if needed.',
                        style: TextStyle(color: AppColors.muted, fontSize: 12, height: 1.35),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 20),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppColors.error,
                  side: BorderSide(color: AppColors.error.withValues(alpha: 0.45)),
                  minimumSize: const Size.fromHeight(48),
                ),
                onPressed: () async {
                  final ok = await confirmAction(
                    context,
                    title: 'Sign out?',
                    message: 'You will need to sign in again to view your requests.',
                    confirmLabel: 'Sign out',
                    destructive: true,
                  );
                  if (!ok) {
                    return;
                  }
                  await session.signOut();
                },
                icon: const Icon(Icons.logout),
                label: const Text('Sign out'),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _ProfileRow extends StatelessWidget {
  const _ProfileRow({required this.icon, required this.label, required this.value});

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              color: AppColors.softBlue,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, size: 18, color: AppColors.navyMid),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: const TextStyle(color: AppColors.muted, fontSize: 12, fontWeight: FontWeight.w600)),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: const TextStyle(color: AppColors.text, fontWeight: FontWeight.w600, height: 1.3),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
