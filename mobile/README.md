# AI Туслах — оюутны мобайл апп (Flutter)

Мобайл програмчлал (F.CSM317) бие даалт. Оюутан багшийн материалыг 7 хоногоор үзэж,
материалаас эх сурвалжтай хариулт авч (AI чат), лабораторийн ажил / бие даалтаа илгээж,
флэшкартаар давтаж, бүх хичээлийн эцсийн хугацааг нэг дороос харна.

Дизайн (Figma): https://www.figma.com/design/XcHZkVpYf8ydT7wo6j5Pfs

## Бүтэц

```
lib/
  main.dart                апп эхлэх цэг (provider + go_router)
  router.dart              дэлгэцүүдийн хаяг, нэвтрээгүй бол /login
  core/
    api.dart               REST API клиент: JSON, файл илгээх, SSE урсгал, алдааны код
    http_client*.dart      web: browser fetch (cookie), Android/iOS: cookie-г өөрөө хадгална
    repo.dart              бэлэн дуудлагууд (courses, materials, labs, deadlines, progress)
    theme.dart             Figma «Theme» өнгө, Inter / Manrope фонт
    errors.dart            серверийн алдааны код → монгол текст
    format.dart            огноо, хэмжээ
  models/models.dart       User, Course, CourseMaterial, Lab, Submission, Flashcard, Citation, Deadline
  state/session.dart       нэвтэрсэн хэрэглэгч (ChangeNotifier)
  widgets/common.dart      IconBox, Pill, AppCard, AsyncView … (Figma компонентууд)
  screens/                 9 дэлгэц: login, register, courses, course (4 таб), lab detail, pdf,
                           deadlines, profile
```

## Өгөгдлийн сантай холболт

Апп нь FastAPI сервертэй (REST, `/api/...`) холбогдоно; сервер PostgreSQL (Neon) өгөгдлийн
сантай ажиллана. Өгөгдлийн сангийн нууц мэдээлэл апп дотор байхгүй.

## Ажиллуулах (VS Code терминал)

1. Серверийг асаах (өөр терминалд). Апп `127.0.0.1:5555` дээр ажиллах тул тэр хаягийг
   `EXTRA_ORIGINS`-оор нэмж зөвшөөрнө (вэб сайтын `FRONTEND_ORIGIN` хэвээр ажиллана):

   ```bash
   cd ../Diploma/backend && EXTRA_ORIGINS=http://127.0.0.1:5555 uv run fastapi dev app/main.py --port 8000
   ```

2. Аппыг Chrome дээр ажиллуулах (Chrome-ийн DevTools → утасны хэмжээ):

   ```bash
   flutter pub get
   flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5555 --dart-define=API_URL=http://127.0.0.1:8000
   ```

   `localhost` биш `127.0.0.1` ашиглана: ингэснээр вэб сайтын (localhost) нэвтрэлтийн cookie
   апптай холилдохгүй.

   Вэб аппыг сервертэй **өөр домэйн** дээр байршуулбал (жишээ нь `app.example.mn` ба
   `api.other.mn`) хөтөч `SameSite=Lax` cookie-г илгээхгүй. Тэр үед серверт
   `AUTH_COOKIE_SAMESITE=none` ба `EXTRA_ORIGINS=https://app.example.mn` гэж өгнө (хоёулаа HTTPS
   байх ёстой). Android / iOS апп cookie-г өөрөө илгээдэг тул энэ тохиргоо хэрэггүй.

3. Android (дараа нь хэрэгтэй бол): `flutter config --enable-android`, `flutter create --platforms android .`,
   серверийг `--host 0.0.0.0`-оор асааж, `--dart-define=API_URL=http://<компьютерийн IP>:8000`
   (emulator: `http://10.0.2.2:8000`).

## Шалгах

```bash
flutter analyze
flutter test
```
