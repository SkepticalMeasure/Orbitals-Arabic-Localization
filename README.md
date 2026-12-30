# تعريب Orbitals | Orbitals Arabic

تعريب غير رسمي ومجاني للعبة **Orbitals** (الإصدار **1.0.5**) عبر **OrbitalsPCRecomp / Liftoff**، مع واجهة كاملة من اليمين إلى اليسار (RTL) وخطوط مخصّصة للقوائم والترجمة.

Unofficial, free Arabic localization for **Orbitals (1.1.2)** running on **OrbitalsPCRecomp (Liftoff)**, featuring opt-in right-to-left (RTL) menus and split OFL Arabic typography.

![Arabic title screen](docs/preview_title.jpg)

![RTL UI preview](docs/preview_rtl.jpg)

---

## المميزات | Features

- **2,736 نصًا معرّبًا + 36 نصًا مضافًا:** الحوار وترجمة المشاهد والقوائم والأهداف والإعدادات والألعاب المصغّرة، مع 137 نصًا تُركت على حالها (اتفاقية الاستخدام، أسماء الشركات والمنصات، الشعارات اليابانية).
- **لغة مستقلة (`ar-DZ`):** تظهر باسم **«العربية»** في قائمة اللغات (بأرقام `0-9`) دون استبدال الإنجليزية أو أي لغة أخرى (عدا الكورية التي يُستبدل خطها مؤقتًا).
- **اتجاه RTL انتقائي:** تُعكس القوائم والإعدادات والحوار والأهداف فقط، بينما تبقى مؤشرات التصويب والأشرطة ومخططات الأزرار وأذرع التحكم وشاشة اللعب المنقسمة بترتيبها الأصلي.
- **شاشة عنوان معرّبة:** استبدال كلمة `ORBITALS` بشعار عربي أصلي **«مدارات»** فوق نفس النجمة الحمراء والشعار الياباني `オービタルズ` (جميع الطبقات الخمس: `T_UI_OrbitalsLogo` و`T_UI_Logo_Outline` و`T_UI_Logo_Outline_star` و`T_UI_Logo_Stroke` و`T_UI_Logo_Flat`).
- **خطوط حرة مدمجة (SIL OFL 1.1):** **Changa** (800/600) للقوائم و**Scheherazade New** (Bold) للترجمة.
- **مثبّت آمن:** يضيف ثلاثة ملفات `_P` فقط داخل `Orbitals_data\romfs\Orbitals\Content\Paks` (يعمل مع مشغّل Liftoff والتشغيل المباشر)، يتحقق من بصمة SHA-256، ويرفض التعديل عند اختلاف الإصدار أو تعارض مع مود آخر.

![Subtitle font preview](docs/preview_fonts.jpg)

## التوافق | Compatibility

| المنفذ / Port | الإصدار / Version | الحالة / Status |
|---|---|---|
| [`Dimi-Sama/OrbitalsPCRecomp`](https://github.com/Dimi-Sama/OrbitalsPCRecomp) (Liftoff) | **Orbitals 1.1.2** | مدعوم / Supported |
| [`STS78721/ORBIT`](https://github.com/STS78721/ORBIT) | Orbitals 1.0.5 | غير مدعوم حاليًا / Not supported yet |

## التثبيت والإزالة

<div dir="rtl">

1. أغلق اللعبة.
2. فك ضغط ملف `Orbitals-Arabic-1.0.zip` بالكامل إلى مجلد أولًا، ثم شغّل `Orbitals-Arabic-Installer.bat` (واجهة رسومية، موصى به) واختر المجلد الذي يحتوي على `Orbitals.exe` (أو اسحب مجلد اللعبة وأفلته داخل النافذة). يتوفر أيضًا `Install-Arabic.bat` كبديل سريع.
3. داخل اللعبة: الإعدادات ← اللغة ← النص ← «العربية».
4. للإزالة: اضغط **إزالة التعريب** من الواجهة أو شغّل `Uninstall-Arabic.bat`.

> **ملاحظة:** اللغة الكورية غير متاحة ما دام التعريب مثبّتًا. اللافتات ثلاثية الأبعاد تبقى كما في كل لغات اللعبة. لتعديل شعار العنوان عند البناء من المصدر يلزم وجود `texconv.exe` (DirectXTex) أو تمرير `--no-logo`.

</div>

## البناء من المصدر | Building from Source

لا يحتوي المستودع على أي ملفات أصلية من اللعبة. يلزمك نسختك الخاصة من **Orbitals 1.1.2** عبر OrbitalsPCRecomp وبايثون 3.

No game assets are included. You need your own copy of **Orbitals 1.1.2** (via OrbitalsPCRecomp) and Python 3.

```powershell
pip install -r requirements.txt
$env:ORBITALS_GAME_DIR = "G:\Games\Orbitals\OrbitalsPCRecomp-0.2.1"

# Verify translation table
python -B -X utf8 tools/tr.py final

# Build package files
python -B -X utf8 tools/build.py

# Assemble release folder
python -B -X utf8 tools/pack.py arabic Orbitals-Arabic-1.0 1.0
```

## بنية المستودع | Repository Structure

```text
assets/         Transparent Arabic title logo layer (title_madarat.png)
translations/   Arabic translations (ar_all.tsv, extra.tsv, fixes.tsv, batches/), STYLE.md, GLOSSARY.tsv
fonts/          Bundled OFL source fonts (Changa, Scheherazade New) + SIL OFL 1.1 licenses
installer/      End-user Windows GUI/CLI installer, assets/ (starfield bg + Changa TTFs), READMEs, licenses
tools/          Self-contained build, RTL patcher, locres/pak/IoStore tools, linter, packager
tools/dev/      Exploratory R&D scripts and automated test harness helpers
docs/           Progress notes, test report, release notes, and preview screenshots
```

## الترخيص وإخلاء المسؤولية | License & Disclaimer

- تعديل غير رسمي ومجاني لا يرتبط بمطوّري اللعبة أو ناشريها. يلزمك امتلاك نسختك الخاصة من اللعبة.
- الخطوط المرفقة (`Changa` و`Scheherazade New`) مرخّصة تحت **SIL OFL 1.1** (انظر `fonts/` و`installer/licenses/`).
- Unofficial, free fan localization. Not affiliated with the game's developers or publishers. Bring your own copy of the game.
