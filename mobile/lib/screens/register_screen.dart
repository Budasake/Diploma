import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/models.dart';
import '../state/session.dart';
import '../widgets/common.dart';

/// Student sign-up (the organization list comes from the server).
class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  int? _organizationId;
  bool _busy = false;
  String? _error;

  Future<List<Organization>> _loadOrganizations() async {
    final list = await context.read<Session>().api.get('/organizations') as List;
    return list.map((j) => Organization.fromJson(j as Map<String, dynamic>)).toList();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.read<Session>().register(
            fullName: _name.text,
            email: _email.text,
            password: _password.text,
            organizationId: _organizationId!,
          );
    } catch (e) {
      setState(() => _error = errorMessage(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          backgroundColor: AppColors.background,
          leading: IconButton(
            tooltip: 'Буцах',
            icon: const Icon(LucideIcons.arrowLeft),
            onPressed: () => context.go('/login'),
          ),
        ),
        body: AsyncView<List<Organization>>(
          load: _loadOrganizations,
          builder: (context, organizations, _) => SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
            child: Form(
              key: _form,
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Text('Бүртгүүлэх', style: display(28)),
                const SizedBox(height: 6),
                const Muted('Оюутны бүртгэл үүсгээд багшийн өгсөн кодоор хичээлдээ нэгдэнэ.', size: 14),
                const SizedBox(height: 24),
                TextFormField(
                  controller: _name,
                  decoration: const InputDecoration(labelText: 'Овог нэр', prefixIcon: Icon(LucideIcons.user, size: 18)),
                  validator: (v) => (v == null || v.trim().length < 2) ? 'Нэрээ оруулна уу' : null,
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _email,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(labelText: 'Имэйл', prefixIcon: Icon(LucideIcons.mail, size: 18)),
                  validator: (v) => (v == null || !v.contains('@')) ? 'Имэйлээ зөв оруулна уу' : null,
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _password,
                  obscureText: true,
                  decoration: const InputDecoration(labelText: 'Нууц үг (8+ тэмдэгт)', prefixIcon: Icon(LucideIcons.lock, size: 18)),
                  validator: (v) => (v == null || v.length < 8) ? 'Хамгийн багадаа 8 тэмдэгт' : null,
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<int>(
                  initialValue: _organizationId,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Сургууль', prefixIcon: Icon(LucideIcons.graduationCap, size: 18)),
                  items: [
                    for (final o in organizations) DropdownMenuItem(value: o.id, child: Text(o.name, overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (v) => setState(() => _organizationId = v),
                  validator: (v) => v == null ? 'Сургуулиа сонгоно уу' : null,
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: AppColors.red, fontSize: 13)),
                ],
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  child: _busy
                      ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Text('Бүртгүүлэх'),
                ),
              ]),
            ),
          ),
        ),
      );
}
