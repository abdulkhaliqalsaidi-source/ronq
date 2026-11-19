# مِداد | MIDAD — منبع المعرفة، ووجهة التقنية

منصة تجارة إلكترونية متكاملة وشاملة (Omnichannel E-commerce Platform) بتجربة تسوق عربية أصيلة متوافقة مع معايير RTL، تجمع بين تجربة بيع الكتب والأدوات المكتبية والإلكترونيات الاستهلاكية مع الفوترة الضريبية الإلكترونية المعتمدة (ZATCA Phase 2).

---

## 🌟 الميزات الرئيسية للمنصة

### 🎨 الواجهة الأمامية (Frontend - Vue 3 & Vuetify)
* **هوية بصرية معاصرة**: باللونين الأزرق الحبري الملكي (`#0D2240`) والسماوي السيبراني (`#0096C7`).
* **دعم كامل للغة العربية (RTL)** وتصميم متجاوب 100% مع الهواتف والشاشات اللوحية والمكتبية.
* **قائمة ضخمة (Mega Menu)** متعددة المستويات لتصفح الكتب، التقنية، الأجهزة الذكية، والأدوات المدرسية.
* **فلاتر تصفح ذكية (Faceted Search & Filtering)**: تصفية متقدمة حسب الفئات، الماركات، نطاق السعر، والتوفر.
* **خدمات مِداد الحصرية**:
  * **مِداد كير (Midad Care)**: تتبع وتقديم طلبات الصيانة والضمان برقم السيريال أو IMEI.
  * **خدمة استبدال الأجهزة (Trade-In)**: تسعير فوري ومباشر للأجهزة القديمة واستبدالها برصيد مشتريات.
  * **بطاقة خصم مِداد الرقمية (MIDAD Card)**: خصم فوري 10% على الكتب والإصدارات الثقافية.
  * **خدمة الشراء للشركات والمؤسسات (B2B / RFQ)**: طلب عروض أسعار للكميات والشركات.
* **إتمام الطلب السلس (Checkout Flow)**: شحن للمنزل أو استلام فوري من معارض مِداد (Click & Collect).
* **دعم PWA**: تثبيت كـ تطبيق ويب تقدمي يعمل دون اتصال.

### ⚙️ الباك إند والأنظمة الخلفية (Backend - Django 4.2 REST API)
* **معمارية خدمات ومحددات صارمة (Service & Selector Architecture)** وفصل المهام.
* **الفوترة الضريبية الإلكترونية (ZATCA Phase 2 e-Invoicing)**: توليد رمز الاستجابة السريعة (QR Code Base64 TLV) وفواتير PDF ضريبية معتمدة.
* **محرك العروض والقسائم**: خصومات ترويجية، فحص BIN البطاقات البنكية، وكوبونات مجدولة.
* **إدارة الفروع والمخزون الموزع (Omnichannel)**: استعلام المخزون اللحظي وحساب أقرب فرع عبر إحداثيات GPS.
* **نظام إشعارات متعدد القنوات**: SMS، بريد إلكتروني، وواتساب بتنبيهات حية لحالات الطلب.
* **لوحة تحليلات تنفيذية (Executive Analytics)**: مؤشرات أداء KPI وتقارير ضريبية ومخزون منخفض.
* **توثيق كامل للـ API**: OpenAPI 3.0 عبر Swagger UI و Redoc (`drf-spectacular`).

---

## 🏗️ البنية التقنية (Tech Stack)

* **Backend**: Python 3.11, Django 4.2 LTS, Django REST Framework, SQLite (Dev) / PostgreSQL (Prod), Celery / Redis.
* **Frontend**: Vue 3 (Composition API), Vite, Vuetify 3, Pinia, Vue Router 4, Vue I18n, TanStack Vue Query.
* **Quality Assurance**: Pytest (83/83 Tests Passed - 100% coverage for core domains).

---

## 🚀 دليل التشغيل المحلي (Getting Started)

### 1. تشغيل الباك إند (Backend)
```powershell
cd backend

# تفعيل البيئة الافتراضية وتثبيت الحزم
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# تطبيق الهجرات وقاعدة البيانات
python manage.py migrate

# تشغيل خادم التطوير
python manage.py runserver 127.0.0.1:8000
```
* فحص الجاهزية: [http://127.0.0.1:8000/api/v1/health/ready/](http://127.0.0.1:8000/api/v1/health/ready/)
* وثائق الـ API: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)

### 2. تشغيل الفرونت إند (Frontend)
```powershell
cd frontend

# تثبيت الحزم وتشغيل خادم Vite
npm install
npm run dev
```
* رابط المتجر: [http://localhost:5175/](http://localhost:5175/)

### 3. تشغيل الاختبارات الآلية (Testing)
```powershell
cd backend
pytest -v
```

---

## 📄 الترخيص وحقوق الملكية
جميع الحقوق محفوظة © 2026 متجر مِداد (MIDAD Store).
