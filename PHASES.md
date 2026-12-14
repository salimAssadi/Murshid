# Murshid — توثيق المراحل (بأسلوب السنيور)

هذا الملف هو المرجع الرسمي لخارطة بناء المنتج والتعلّم معًا.

**الهدف المزدوج:**
1. تعلّم هندسة الذكاء الاصطناعي كما يعمل **سنيور Backend/AI Engineer**
2. الوصول في النهاية إلى **منتج Demo جاهز** يُعرض في المقابلة

**المنتج:** Murshid — مساعد معرفة مؤسسي (Knowledge Copilot) + وكلاء عمليات لاحقًا.  
**الستاك الأساسي:** Python + FastAPI + PostgreSQL (+ pgvector لاحقًا) + Alembic + Docker  
**خلفية المتعلّم المعتمدة في الشرح:** Backend قوي بـ PHP (Laravel-like) + خبرة RAG سابقة  
**المرحلة الحالية:** `3` ✅ — التالية: `4`

---

## قاعدة التعلّم المتفق عليها

في كل مرحلة نسير بهذا الترتيب:

1. شرح المفاهيم بأسلوب سنيور (مقارنة مبتدئ vs سنيور)
2. تحديد المتطلبات والمخرجات وDefinition of Done
3. التنفيذ في المشروع
4. توثيق ما تعلّمناه هنا بعد الإنجاز

**قاعدة ذهبية:** نتعلّم بأساليب السنيور فقط — لا اختصارات رخيصة تُعلم عادات سيئة.

---

## فهرس سريع

| المرحلة | الاسم | الحالة | المخرج |
|--------:|-------|--------|--------|
| 0 | الهيكل + Alembic | ✅ مكتملة | خدمة حقيقية قابلة للتشغيل |
| 1 | Auth + Workspaces + RBAC | ✅ مكتملة | هوية + عزل + صلاحيات |
| 2 | Document Ingestion | ✅ مكتملة | معرفة الشركة داخل النظام |
| 3 | Basic RAG Chat | ✅ مكتملة | سؤال/جواب مع مصادر |
| 4 | Advanced RAG | ⏳ قادمة | استرجاع عالي الجودة + رفض آمن |
| 5 | Agents + MCP | ⏳ قادمة | تنفيذ مهام بأدوات وحدود |
| 6 | Evals + Cost + Observability | ⏳ قادمة | إثبات الجودة والتكلفة في الإنتاج |
| 7 | Demo Product | ⏳ قادمة | منتج جاهز للعرض والمقابلة |

---

# القسم أ — توثيق كل المراحل (الخطة التفصيلية المتفق عليها)

> هذا القسم يوثّق **ماذا سنبني في كل مرحلة** بنفس العمق الذي اتفقنا عليه، حتى قبل التنفيذ.

---

## المرحلة 0 — الهيكل العظمي (Skeleton + Alembic)

### هدف المرحلة بجملة واحدة
نبني **هيكل منتج حقيقي** يعمل محليًا/على Docker، حتى لو لم يوجد ذكاء اصطناعي بعد.

### لماذا هذه المرحلة مهمة؟
كثير يبدأ بـ notebook يجيب على سؤال… ثم يفشل في التوظيف لأن الشركات تسأل:
- أين الـ API؟
- أين الطبقات؟
- أين قاعدة البيانات؟
- كيف تشغّله بـ Docker؟
- كيف تُدار تغييرات الجداول؟

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| سكربت/notebook | خدمة FastAPI بطبقات |
| تعديل الجداول يدويًا أو `create_all()` دائمًا | Alembic migrations بتاريخ واضح |
| أسرار داخل الكود | `.env` + settings typed |
| «يعمل على جهازي» | Docker Compose قابل للتكرار |
| كل المنطق في ملف واحد | `api` / `services` / `repositories` / `models` |

### خريطة عقلية من PHP → Python

| PHP / Laravel | Murshid (Python) |
|---------------|------------------|
| Laravel API | FastAPI |
| Form Request / Resource | Pydantic schemas |
| Eloquent Model | SQLAlchemy models |
| Controller | Router (thin) |
| Service | Service layer |
| Repository | Repository layer |
| `.env` + config | pydantic-settings |
| Migrations | Alembic |
| PHPUnit | pytest |

### ماذا تشمل المرحلة؟
- مشروع Python منظم
- FastAPI + `/health`
- PostgreSQL
- Docker Compose
- Alembic baseline
- جداول أولية: `users`, `workspaces`
- README تشغيل

### ماذا لا تشمل؟
- Auth كامل
- RAG
- Agents

### Definition of Done
- [x] `docker compose up` (أو تشغيل مكافئ) يعمل
- [x] `/health` و`/docs` يعملان
- [x] schema عبر Alembic وليس سحر الإقلاع

---

## المرحلة 1 — Auth + Workspaces + RBAC

### هدف المرحلة بجملة واحدة
أي طلب محمي يعرف: **من المستخدم؟** و**هل مسموح له؟** و**داخل أي Workspace؟**

### لماذا قبل RAG؟
بدون هذه المرحلة، RAG لاحقًا غير آمن وغير قابل للتوظيف:
- من يرفع المستندات؟
- من يرى مستندات مساحة أخرى؟
- من يدعو أعضاء؟

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| Login يرجع user id فقط | JWT + صلاحيات + عزل بيانات |
| كل شيء في الـ route | API رفيع → Service → Repository |
| كلمة مرور ضعيفة/نصية | bcrypt hashing |
| نسيان membership | جدول `workspace_members` + roles |
| تعديل DB يدويًا | migration Alembic جديد |

### المفاهيم الأساسية
1. **Authentication ≠ Authorization**
2. **JWT** (`Authorization: Bearer ...`)
3. **Workspace = حدود العزل**
4. **RBAC:** `admin` | `manager` | `member`

### القاعدة الذهبية
> لا تثق أبدًا بـ `workspace_id` القادم من المستخدم قبل التحقق أنه عضو في المساحة.

### المتطلبات الوظيفية المتفق عليها
- Register / Login / Me
- إنشاء مساحة + إضافة المالك كـ admin داخل Transaction واحدة
- قائمة المساحات للمستخدم فقط
- إدارة الأعضاء: إضافة / تغيير دور / حذف (admin)
- منع حذف المالك أو إنزال دوره عن admin

### Definition of Done
- [x] JWT يعمل
- [x] عزل غير الأعضاء (`403`)
- [x] admin فقط يدير الأعضاء
- [x] migration `0002_phase1` مطبّق
- [x] اختبارات المسارات الحرجة

---

## المرحلة 2 — Document Ingestion

### هدف المرحلة بجملة واحدة
إدخال معرفة الشركة إلى النظام بشكل قابل للتتبع وإعادة المعالجة.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| رفع ملف وحفظه فقط | pipeline حالات: queued → processing → ready/failed |
| chunk عشوائي | chunking واعٍ مع metadata (ملف/صفحة) |
| فشل صامت | أخطاء مسجّلة وحالة failed واضحة |
| كل الملفات عامة | كل مستند مربوط بـ `workspace_id` |

### ماذا سنبني؟
- رفع PDF / Markdown / TXT
- استخراج النص وتنظيفه
- تقسيم (chunking) + metadata
- حالات المعالجة
- إعادة فهرسة / حذف مستند مع تنظيف بياناته
- endpoints محمية بعضوية الـ workspace

### خارج النطاق الآن
- الإجابة الذكية (مرحلة 3)
- hybrid retrieval المتقدم (مرحلة 4)

### Definition of Done
- [x] رفع مستند داخل workspace يظهر بحالة ready
- [x] chunks موجودة في DB
- [x] مستخدم من مساحة أخرى لا يرى المستند
- [x] migration جديد عبر Alembic (`0003_phase2`)

---

## المرحلة 3 — Basic RAG Chat

### هدف المرحلة بجملة واحدة
أول تجربة منتج حقيقية: اسأل مستندات المساحة واحصل على جواب مرتبط بمصادر.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| لصق النص كاملًا في الـ prompt | retrieval + context محدود |
| جواب بدون مصدر | citations `[1][2]` |
| لا حفظ للمحادثة | conversations + messages |
| تجاهل التكلفة | تسجيل أولي للـ tokens/latency إن أمكن |

### ماذا سنبني؟
- embeddings + تخزين متجهات (مثل pgvector)
- سؤال/جواب من مستندات الـ workspace فقط
- citations بسيطة
- حفظ المحادثة
- (اختياري مبكر) streaming

### خارج النطاق
- BM25/rerank المتقدم
- Agents

### Definition of Done المتوقع
- [x] سؤال على مستند معروف يعيد جوابًا مع مصدر
- [x] العزل حسب workspace مستمر
- [x] مسار API واضح للمحادثة

---

## المرحلة 4 — Advanced RAG

### هدف المرحلة بجملة واحدة
رفع جودة الاسترجاع إلى مستوى يُطلب في وظائف AI Engineer.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| vector search فقط | Hybrid: dense + BM25 + RRF |
| أخذ أول نتائج كما هي | reranking
| التلفيق عند الجهل | refusal صريح عند ضعف الأدلة |
| لا تتبع | تسجيل ما تم استرجاعه (retrieval traces) |

### ماذا سنبني؟
- Dense retrieval
- Sparse retrieval (BM25)
- دمج النتائج (RRF)
- Reranker
- وضع `strict` (مستندات فقط) مع رفض آمن
- تحسين citations

### لماذا هذه المرحلة حاسمة للتوظيف؟
سوق AI Engineer يكرر بقوة: **RAG + جودة الاسترجاع + عدم الهلوسة**.

### Definition of Done المتوقع
- [ ] سؤال داخل المعرفة يستشهد بمصدر صحيح
- [ ] سؤال خارج المعرفة يُرفض بوضوح
- [ ] أثر الاسترجاع قابل للمراجعة

---

## المرحلة 5 — Agents + MCP

### هدف المرحلة بجملة واحدة
تحويل النظام من «سؤال/جواب» إلى «تنفيذ مهام مضبوطة».

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| الاعتماد الأعمى على إطار | فهم agent loop يدويًا ثم LangGraph |
| أدوات بلا حدود | step limit + audit log |
| أفعال خطرة تلقائيًا | human-in-the-loop للموافقة |
| لا معيارية للأدوات | MCP tool واحد على الأقل |

### ماذا سنبني؟
- وكيل: يخطّط → يستدعي أدوات → يلاحظ → يجيب
- أدوات مثل: `search_docs`, `get_document_chunk`, `summarize_conversation`, `create_support_ticket` (داخلي)، حاسبة آمنة
- حد أقصى للخطوات
- موافقة بشرية قبل الأدوات الحساسة
- MCP server يعرض `search_docs`

### Definition of Done المتوقع
- [ ] مهمة متعددة الخطوات تُنفَّذ وتُوثَّق
- [ ] لا تجاوز لحد الخطوات
- [ ] فعل حسّاس يتطلب موافقة

---

## المرحلة 6 — Evals + Cost + Observability

### هدف المرحلة بجملة واحدة
إثبات أن النظام ليس «demo لطيفًا» بل قابل للتشغيل والقياس.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| «يبدو جيدًا» | Golden set + مقاييس |
| لا ميزانية | daily budget لكل workspace |
| لا CI للجودة | quality gate يفشل عند التراجع |
| لوجات عشوائية | latency/tokens/cost منظمة |

### ماذا سنبني؟
- Golden set ≥ 30 سؤال
- مقاييس: faithfulness, answer relevancy, citation accuracy, refusal correctness
- تتبع التكلفة والزمن
- حد ميزانية يومي
- لوحة/تقرير مقاييس بسيط
- GitHub Action يفشل إذا انخفضت الجودة تحت عتبة

### Definition of Done المتوقع
- [ ] `eval` يعمل بأمر واحد
- [ ] الميزانية تُحترم
- [ ] CI gate موجود

---

## المرحلة 7 — منتج Demo جاهز

### هدف المرحلة بجملة واحدة
تحويل العمل إلى قصة محفظة قوية يمكن لأي مهندس تشغيلها وفهمها بسرعة.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| مشروع بلا README واضح | تشغيل خلال دقائق + توثيق قرارات |
| إخفاء القيود | ذكر القيود بصدق |
| لا بيانات تجريبية | seed data واقعية |
| لا UI للمسار الأساسي | واجهة تغطي التدفق الرئيسي |

### ماذا سنبني؟
- UI للمسارات الأساسية (رفع/شات/أعضاء/مقاييس)
- seed data (سياسات شركة وهمية)
- README احترافي + مخطط معماري
- قائمة قيود صريحة (honest limitations)
- قصة مقابلة جاهزة

### جملة المقابلة المستهدفة
> بنيت منصة معرفة مؤسسية production-oriented: ingestion، hybrid RAG، agentic workflows مع MCP وhuman approval، مع eval gates ومراقبة تكلفة، ونشر عبر Docker.

---

# القسم ب — الشرح التفصيلي للمراحل المنجزة (0 و 1)

> هنا نشرح **ما نُفّذ فعلًا** بنفس أسلوب الدروس التي قدّمناها كمعلّم سنيور.

---

## المرحلة 0 — التفصيل بعد التنفيذ ✅

### الهدف الذي حققناه
تحويل المجلد الفارغ إلى خدمة خلفية حقيقية جاهزة للتوسع، مع إدارة schema محترفة.

### ماذا فعل المبتدئ عادةً؟ وماذا فعلنا نحن؟

| العادة الضعيفة | ما طبّقناه |
|----------------|------------|
| البدء بـ RAG مباشرة | بدأنا بهيكل منتج |
| `create_all()` دائمًا عند الإقلاع | تصحيح إلى Alembic |
| خلط المنطق في مكان واحد | طبقات واضحة منذ البداية |
| Docker مؤجل | Docker-first مع hot reload |

### مسار التصحيح السنيور الذي نفذناه
في البداية استخدمنا `create_all()` مؤقتًا للسرعة، ثم قبل المرحلة 1 قمنا بتصحيح سنيور:

1. إزالة إنشاء الجداول من إقلاع التطبيق
2. إدخال Alembic
3. كتابة baseline migration: `0001_baseline`
4. جعل URL قاعدة البيانات يُحقن من settings داخل `alembic/env.py`
5. مراجعة autogenerate وحذف drift فاضي (لا نلتزم migration بلا معنى)

### الدرس المهم عن Alembic (كما شرحناه)
Alembic ≈ Laravel Migrations:

| Laravel | Alembic |
|---------|---------|
| `php artisan migrate` | `alembic upgrade head` |
| `migrate:rollback` | `alembic downgrade -1` |
| `database/migrations` | `alembic/versions` |

وأسلوب السنيور:
1. عدّل الـ Model
2. ولّد revision (`--autogenerate` عند الحاجة)
3. **راجع الملف يدويًا**
4. طبّق `upgrade head`
5. احفظ الـ migration في Git

### التشغيل الحالي (بعد التحويل إلى Docker)
- API: Python **3.12** داخل الحاوية
- DB: PostgreSQL 16 على المنفذ المضيف `5433`
- عند الإقلاع: انتظار DB → `alembic upgrade head` → Uvicorn `--reload`
- `/health` يفحص التطبيق وقاعدة البيانات

### الملفات الأساسية التي رسّخت المرحلة 0
- `app/main.py` — نقطة الدخول
- `app/core/config.py` — الإعدادات
- `app/core/database.py` — الاتصال والجلسة
- `app/api/routes/health.py` — فحص الحياة
- `alembic/` + `alembic.ini` — إدارة الـ schema
- `docker-compose.yml` + `Dockerfile` + `docker/entrypoint.sh`

### نتيجة المرحلة 0
أساس نظيف يمكن البناء عليه دون ديون تقنية مبكرة.

---

## المرحلة 1 — التفصيل بعد التنفيذ ✅

### الهدف الذي حققناه
بناء طبقة الهوية والصلاحيات والعزل، قبل إدخال أي معرفة أو RAG.

### الدرس المركزي الذي اتفقنا عليه
RAG بدون Auth/RBAC = خطر وقصة ضعيفة في المقابلة.  
لذلك المرحلة 1 سبقت المستندات والاسترجاع.

### المفاهيم التي شرحناها ثم طبّقناها

#### 1) Authentication ≠ Authorization
- Authentication: إثبات الهوية (register/login/JWT)
- Authorization: التحقق من الحق داخل Workspace (membership + role)

#### 2) JWT كحارس للطلبات
بعد نجاح الدخول/التسجيل نُصدر access token.  
العميل يرسله في الهيدر، و`get_current_user` يحوّله إلى مستخدم حقيقي من قاعدة البيانات.

هذا يشبه فكرة Sanctum/Passport من حيث حماية الـ API، لكن بتطبيق JWT مباشر مناسب لتعلّم الأساسيات بوضوح.

#### 3) Workspace هو حدود البيانات
كل شيء لاحقًا (مستندات، محادثات، وكلاء) يجب أن يعيش داخل Workspace.  
العضوية تُخزَّن في `workspace_members`.

#### 4) RBAC العملي
| الدور | ماذا يستطيع؟ |
|------|----------------|
| `admin` | إدارة الأعضاء + المساحة |
| `manager` | أعلى من member (للتوسع اللاحق) |
| `member` | استخدام المساحة |

عند إنشاء مساحة:
1. إنشاء `workspace`
2. إضافة المالك كعضو بدور `admin`
3. تنفيذ ذلك في **Transaction واحدة** (إما الاثنان أو لا شيء)

### الطبقات كما يعمل السنيور

```text
HTTP Request
  → api/routes          (validation + status codes)
  → services            (قواعد العمل)
  → repositories        (SQL/ORM فقط)
  → database
```

- Routes رفيعة
- Services تقرر
- Repositories تقرأ/تكتب فقط

### الأمان الذي اعتبرناه غير قابل للتفاوض
1. password hashing بـ bcrypt فقط  
2. رسالة login موحّدة (`Invalid credentials`)  
3. Validation عبر Pydantic  
4. كل عملية مساحة تتحقق من العضوية  
5. أسرار JWT في `.env`  
6. أي تغيير جداول عبر Alembic (`0002_phase1`)

### Endpoints التي أصبحت جاهزة
- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `POST /workspaces`
- `GET /workspaces`
- `GET /workspaces/{id}`
- `GET /workspaces/{id}/members`
- `POST /workspaces/{id}/members` (admin)
- `PATCH /workspaces/{id}/members/{user_id}` (admin)
- `DELETE /workspaces/{id}/members/{user_id}` (admin)

### خريطة الملفات التي تنفّذ المرحلة 1
| الملف | دوره في أسلوب السنيور |
|------|------------------------|
| `app/core/security.py` | hashing + JWT |
| `app/core/exceptions.py` | أخطاء مجال تُترجم لـ HTTP |
| `app/api/deps.py` | auth guard (مثل middleware) |
| `app/services/auth_service.py` | use-cases المصادقة |
| `app/services/workspace_service.py` | use-cases المساحات والصلاحيات |
| `app/repositories/user_repository.py` | وصول users |
| `app/repositories/workspace_repository.py` | وصول workspaces/members |
| `app/models/workspace_member.py` | جدول العزل الحقيقي |
| `app/models/enums.py` | الأدوار وترتيبها |
| `alembic/versions/...0002_phase1...` | تاريخ التغيير |

### درس سنيور ظهر أثناء التنفيذ (Enum في PostgreSQL)
إنشاء PostgreSQL Enum مرتين يكسر الـ migration.  
الحل الذي طبّقناه: إنشاء النوع مرة واحدة صراحة، واستخدام `create_type=False` عند تعريف العمود.  
هذا مثال حي على فرق المبتدئ/السنيور: المبتدئ ينسخ، السنيور يفهم سلوك قاعدة البيانات.

### الاختبارات التي تثبت المرحلة
- تسجيل/دخول/`me`
- عزل Workspace (غير العضو = 403)
- إضافة عضو ثم السماح له
- منع member من إدارة الأعضاء
- رفض كلمة المرور الخاطئة برسالة موحّدة

### نتيجة المرحلة 1
الآن لدينا حدود أمان وعزل حقيقية، جاهزة لبناء Ingestion وRAG فوقها بدون فوضى صلاحيات.

---

## المرحلة 2 — التفصيل بعد التنفيذ ✅

### الهدف الذي حققناه
إدخال مستندات الـ Workspace عبر pipeline بحالات واضحة، مع استخراج نص وchunking قابل للبحث لاحقًا.

### مبتدئ vs سنيور (ما طبّقناه)
| العادة الضعيفة | ما نفذناه |
|----------------|-----------|
| حفظ ملف فقط | statuses: queued → processing → ready/failed |
| بدون عزل | كل مستند مربوط بـ workspace + فحص عضوية |
| فشل صامت | `error_message` + حالة `failed` |
| حذف ناقص | حذف DB chunks + الملف من التخزين |

### Pipeline الفعلي
```text
Upload → Document(queued) → processing → extract → chunk → save chunks → ready
                                                              ↘ failed + error_message
```

### الملفات الأساسية
| الملف | الدور |
|------|--------|
| `app/models/document.py` | جداول documents + document_chunks |
| `app/services/storage_service.py` | حفظ/حذف الملفات |
| `app/services/extraction_service.py` | TXT/MD/PDF → نص |
| `app/services/chunking_service.py` | تقسيم النص |
| `app/services/document_service.py` | orchestration + صلاحيات |
| `app/api/routes/documents.py` | endpoints |
| `alembic/...0003_phase2...` | migration |

### Endpoints
- `POST /workspaces/{id}/documents`
- `GET /workspaces/{id}/documents`
- `GET /workspaces/{id}/documents/{doc_id}`
- `POST /workspaces/{id}/documents/{doc_id}/reprocess` (manager+)
- `DELETE /workspaces/{id}/documents/{doc_id}` (uploader أو admin)

### قرارات سنيور
1. الأنواع المسموحة فقط: `.txt` `.md` `.pdf`
2. حد الحجم: 10MB
3. التخزين في volume Docker: `/data/uploads`
4. المعالجة متزامنة مع statuses (خلفية لاحقًا إذا لزم)
5. لا RAG بعد — فقط تجهيز المعرفة

### نتيجة التحقق
- Migration: `0003_phase2`
- اختبارات: رفع TXT، عزل workspace، رفض الامتداد غير المدعوم

---

## المرحلة 3 — التفصيل بعد التنفيذ ✅

### الهدف الذي حققناه
أول RAG حقيقي: اسأل مستندات الـ workspace واحصل على جواب مع citations، عبر بوابة LiteLLM واحدة (مع mock mode للاختبارات/دون مفتاح).

### مبتدئ vs سنيور (ما طبّقناه)
| العادة الضعيفة | ما نفذناه |
|----------------|-----------|
| لصق المستند كاملًا في الـ prompt | embed → cosine retrieval (top_k) → سياق محدود |
| SDK مزوّد داخل الـ routes | `LLMClient` فقط (LiteLLM) — تبديل المزوّد من `.env` |
| جواب بلا مصدر | `citations[]` مع chunk/document/snippet |
| لا محادثة | `conversations` + `messages` + tokens/latency |
| الاعتماد على API خارجي في الاختبارات | `LLM_MOCK_MODE=true` embeddings/إجابات حتمية |

### Pipeline الفعلي
```text
Upload (Phase 2) → chunks → EmbeddingService → Vector(1536) على document_chunks
Ask → embed question → similarity_search(workspace) → prompt + sources → LiteLLM complete
     → save user/assistant messages + citations
```

### الملفات الأساسية
| الملف | الدور |
|------|--------|
| `app/services/llm_client.py` | بوابة embeddings + completion (LiteLLM / mock) |
| `app/services/embedding_service.py` | تضمين chunks بعد الرفع |
| `app/services/rag_service.py` | ask flow + صلاحيات |
| `app/repositories/chunk_repository.py` | تحديث embeddings + cosine search |
| `app/repositories/conversation_repository.py` | محادثات/رسائل |
| `app/models/conversation.py` | جداول conversations + messages |
| `app/api/routes/conversations.py` | endpoints |
| `alembic/...0004_phase3...` | extension vector + عمود embedding + جداول الشات |

### Endpoints
- `POST /workspaces/{id}/conversations`
- `GET /workspaces/{id}/conversations`
- `GET /workspaces/{id}/conversations/{cid}/messages`
- `POST /workspaces/{id}/conversations/{cid}/messages` (ask)

### قرارات سنيور
1. Postgres image: `pgvector/pgvector:pg16` + `CREATE EXTENSION vector`
2. بُعد التضمين: 1536 (`text-embedding-3-small`) قابل للضبط عبر `.env`
3. الاسترجاع معزول بـ `workspace_id` + مستندات `ready` فقط
4. لا استدعاء مزوّد من الـ routes أبدًا — فقط عبر `LLMClient`
5. `LLM_MOCK_MODE` للـ CI/المحلي بدون فاتورة

### درس ظهر أثناء التنفيذ
- صورة الـ API القديمة لم تكن تحتوي `pgvector` → التطبيق يسقط عند import النموذج؛ الحل الدائم: إعادة بناء الصورة من `requirements.txt` المحدَّث.
- تعارض `UPLOAD_DIR` بين ملفات الاختبار → `tests/conftest.py` موحّد + `get_settings().upload_dir`.

### نتيجة التحقق
- Migration: `0004_phase3 (head)`
- اختبارات: `7 passed` (تشمل ask + citations + عزل 403 لغير العضو)
- `/health` = ok على Docker

---

## كيف نحدّث هذا الملف بعد كل مرحلة؟

بعد إنهاء أي مرحلة جديدة نضيف في **القسم ب** نفس العناصر:

1. الهدف الذي تحقق  
2. مبتدئ vs سنيور  
3. المفاهيم التي شُرحت  
4. القرارات الأمنية/المعمارية  
5. الملفات والـ endpoints  
6. المشاكل الحقيقية التي ظهرت ودروسها  
7. Definition of Done مع Checkboxes منجزة  

---

## الخطوة التالية

**المرحلة 4 — Advanced RAG**

عند البدء:
1. نشرح Hybrid (dense + BM25) + RRF + rerank + refusal بأسلوب السنيور
2. نرفع جودة الاسترجاع فوق الـ cosine البحث الحالي
3. نوثّق التنفيذ في القسم ب
