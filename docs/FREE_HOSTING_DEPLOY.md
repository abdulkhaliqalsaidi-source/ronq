# دليل رفع منصة رَوْنَق على استضافة مجانية (بقاعدة بيانات SQLite) لتجربة الربط مع المتاجر السعودية

تمت تهيئة المشروع للعمل بقاعدة بيانات **SQLite (`db.sqlite3`)** على الاستضافات المجانية بدون الحاجة إلى PostgreSQL أو خادم Redis مدفوع:

- **قاعدة بيانات SQLite جاهزة** عبر `DB_NAME=db.sqlite3` مع دعم تشغيل Django + Gunicorn + WhiteNoise بدون Redis (`LocMemCache`).
- **تشغيل واجهة Nuxt 3 SSR** مع تمرير تلقائي لمسارات `/api/**` و `/go/**` و `/robots.txt` و `/sitemap.xml` نحو الباك إند.
- **تهيئة تلقائية عند الإقلاع (`bootstrap_deploy`)**: تنشئ الصلاحيات وحساب المدير وبذور المتاجر السعودية (`قولدن سنت`, `سيفورا السعودية`, `آي هيرب`, `نامشي`) تلقائياً إذا كانت قاعدة البيانات فارغة.

---

## الخيار 1 (الأسرع للتجربة المباشرة بضغطة واحدة): Render Blueprint (`render.yaml`)

1. ارفع آخر التعديلات إلى GitHub:
   ```bash
   git add .
   git commit -m "Keep SQLite and prepare free deployment blueprint"
   git push origin main
   ```
2. سجّل دخولك في [render.com](https://render.com) واربط مستودع GitHub (`ronq`).
3. اختر **New + → Blueprint** واختر المستودع؛ سيقرأ Render ملف [`render.yaml`](../render.yaml) وينشئ خدمتين مجانيتين:
   - `rawnaq-backend` (Django + Gunicorn + SQLite)
   - `rawnaq-web` (Nuxt 3 SSR)
4. أدخل كلمة المرور لحساب المدير في `DJANGO_SUPERUSER_PASSWORD`.
5. بعد ظهور رابط الواجهة (مثل `https://rawnaq-web.onrender.com`) أضفه في `FRONTEND_URL` و `PUBLIC_SITE_URL` ضمن إعدادات `rawnaq-backend`.

> **ملاحظة مهمة حول SQLite على خطة Render المجانية**:
> القرص في خطة Render المجانية مؤقت (Ephemeral)، لذا عند إعادة النشر أو الاستيقاظ من السكون قد تعود قاعدة `db.sqlite3` لحالتها الأولية ويُعيد `bootstrap_deploy` إنشاء البيانات المبدئية. هذا ممتاز لتجربة الواجهة والربط السريع، أو يمكن حفظ/إعادة استيراد تغذيات المتاجر عبر ملفات `CSV` من تبويب **التسويق بالعمولة**.

---

## الخيار 2 (SQLite دائم لا يُمسح ومجاني): PythonAnywhere (للباك إند) + Vercel (للواجهة)

إذا أردت أن تبقى ملفات `db.sqlite3` وبيانات المتاجر محفوظة دائماً مجاناً بدون مسح:
1. أنشئ حساب **Beginner (مجاني)** في [pythonanywhere.com](https://www.pythonanywhere.com) وارفع مجلد `backend/` لتشغيل WSGI بقاعدة `db.sqlite3` الدائمة (512 MB تخزين دائم مجاني).
   - *(ملاحظة: حساب PythonAnywhere المجاني يقيّد طلبات HTTP الخارجية للنطاقات غير المدرجة في قائمته البيضاء، لكن رفع ملفات CSV/JSON/XML وإضافة الروابط يدوياً وعمل `/go/<id>` وواجهات API تعمل بالكامل).*
2. انشر `nuxt-frontend/` مجاناً على [vercel.com](https://vercel.com) (Root Directory: `nuxt-frontend`) مع ضبط:
   - `NUXT_API_BASE_INTERNAL=https://<username>.pythonanywhere.com/api/v1`
   - `NUXT_PUBLIC_API_BASE=/api/v1`
   - `NUXT_PUBLIC_SITE_URL=https://<your-app>.vercel.app`
3. في إعدادات `backend` على PythonAnywhere، أضف رابط Vercel في `FRONTEND_URL` / `CORS_ALLOWED_ORIGINS` و `PUBLIC_SITE_URL`.

---

## بدء تجربة الربط مع المتاجر السعودية بعد الرفع

1. افتح لوحة التحكم: `https://<your-frontend-domain>/dashboard/login` بحساب `admin`.
2. من **التسويق بالعمولة والروابط** (`/dashboard/affiliate`):
   - راجع المتاجر السعودية الجاهزة أو أضف متاجر جديدة (مثل: **نايس ون** `niceonesa.com`، **نون** `noon.com`، **أمازون السعودية** `amazon.sa`) مع ضبط `allowed_domains`.
   - جرّب إضافة منتج سريع أو استيراد ملف تغذية `CSV` / `JSON` / `XML` مع خيار الفحص المسبق (`dry_run`).
3. اختبر روابط التتبع `/go/<offer_id>` وتأكد من احتساب النقرات والانتقال الصحيح للمتجر الشريك.
