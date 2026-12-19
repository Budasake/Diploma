import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'core/api.dart';
import 'core/theme.dart';
import 'router.dart';
import 'state/session.dart';

void main() {
  final session = Session(Api())..restore();
  runApp(ChangeNotifierProvider.value(value: session, child: AiTuslahApp(session: session)));
}

class AiTuslahApp extends StatefulWidget {
  const AiTuslahApp({super.key, required this.session});

  final Session session;

  @override
  State<AiTuslahApp> createState() => _AiTuslahAppState();
}

class _AiTuslahAppState extends State<AiTuslahApp> {
  late final _router = buildRouter(widget.session);

  @override
  Widget build(BuildContext context) => MaterialApp.router(
        title: 'AI Туслах',
        debugShowCheckedModeBanner: false,
        theme: buildTheme(),
        routerConfig: _router,
      );
}
