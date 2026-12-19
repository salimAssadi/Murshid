# Murshid — توثيق المراحل (بأسلوب السنيور)

هذا الملف هو المرجع الرسمي لخارطة بناء المنتج والتعلّم معًا.

**الهدف المزدوج:**
1. تعلّم هندسة الذكاء الاصطناعي كما يعمل **سنيور Backend/AI Engineer**
2. الوصول في النهاية إلى **منتج Demo جاهز** يُعرض في المقابلة

**المنتج:** Murshid — وكيل معرفة مؤسسي داخل Workspace. يسترجع من مستندات الشركة، يتذكر خيط المحادثة، يرفض عند ضعف الدليل، ثم ينفّذ مهامًا مضبوطة بأدوات وحدود وموافقة بشرية.  
**الستاك الأساسي:** Python + FastAPI + Next.js BFF + PostgreSQL + pgvector + LangGraph + Alembic + Docker  
**خلفية المتعلّم المعتمدة في الشرح:** Backend قوي بـ PHP (Laravel-like) + خبرة RAG سابقة  
**المرحلة الحالية:** `3` ✅ + أساس Agent Runtime ✅ — التالية: `4`

---

## قاعدة التعلّم المتفق عليها

في كل مرحلة نسير بهذا الترتيب:

1. شرح المفاهيم بأسلوب سنيور (مقارنة مبتدئ vs سنيور)
2. تحديد المتطلبات والمخرجات وDefinition of Done
3. التنفيذ في المشروع
4. توثيق ما تعلّمناه هنا بعد الإنجاز

**قاعدة ذهبية:** نتعلّم بأساليب السنيور فقط — لا اختصارات رخيصة تُعلم عادات سيئة.

---

## فكرة الوكيل المؤسسي

مرشد يعمل كوكيل محكوم، لا كدردشة فوق ملفات.

```text
المستخدم → Next.js BFF → FastAPI (عضوية Workspace)
                         → Service (صلاحيات + سجل المنتج)
                         → LangGraphAgent (thread_id + checkpointer)
                         → Knowledge Plane ثم Tools لاحقًا
                         → جواب + مصادر، أو رفض، أو طلب موافقة
```

خمس ذاكرات تبقى منفصلة:

| الذاكرة | المالك | العمر | الحالة اليوم |
|---------|--------|------|----------------|
| حالة التشغيل | قنوات LangGraph | دورة واحدة | `question` / `context` / `citations` |
| ذاكرة الخيط القصيرة | Checkpointer + `thread_id` | محادثة واحدة عبر الإعادات | ✅ `ws:{workspace}:user:{user}:conv:{id}` |
| سجل المنتج | جدولا `conversations` و`messages` | واجهة + citations + tokens | ✅ مصدر حقيقة الـ UI |
| معرفة الـ Workspace | pgvector على chunks | مستندات المساحة | ✅ cosine معزول بـ `workspace_id` |
| الذاكرة طويلة المدى | LangGraph Store | حقائق عبر المحادثات | المرحلة 5 |

قواعد لا تتغيّر مع تقدّم المراحل:

1. الرسم لا يتحقق من العضوية؛ الخدمة تفعل ذلك قبل `invoke`.
2. التبعيات الحية (`LLMClient`، المستودع، هوية المستأجر) تمر عبر runtime context.
3. كل أداة لاحقًا تُخوَّل داخل Workspace نفسه، بحد خطوات وسجل تدقيق.
4. الاسترجاع يبقى داخل Knowledge Plane حتى بعد إضافة الأدوات.

---

## فهرس سريع

| المرحلة | الاسم | الحالة | المخرج |
|--------:|-------|--------|--------|
| 0 | الهيكل + Alembic | ✅ مكتملة | خدمة حقيقية قابلة للتشغيل |
| 1 | Auth + Workspaces + RBAC | ✅ مكتملة | هوية + عزل + صلاحيات |
| 2 | Document Ingestion | ✅ مكتملة | معرفة الشركة داخل النظام |
| 3 | Basic RAG + أساس Runtime | ✅ مكتملة | سؤال/جواب مع مصادر + خيط LangGraph |
| 4 | Knowledge Plane للوكيل | ⏳ قادمة | استرجاع هجين + رفض آمن + أثر قابل للمراجعة |
| 5 | وكيل مؤسسي: ذاكرة + أدوات + موافقة | ⏳ قادمة | مهام متعددة الخطوات داخل حدود الـ Workspace |
| 6 | Evals + Cost + Observability | ⏳ قادمة | إثبات جودة الاسترجاع والوكيل والتكلفة |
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

## المرحلة 3 — Basic RAG Chat + أساس Agent Runtime

### هدف المرحلة بجملة واحدة
أول تجربة منتج حقيقية: اسأل مستندات المساحة، واحصل على جواب بمصادر، عبر رسم LangGraph يتذكر خيط المحادثة.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| لصق النص كاملًا في الـ prompt | retrieval + context محدود |
| جواب بدون مصدر | citations `[1][2]` |
| لا حفظ للمحادثة | conversations + messages |
| سلسلة استدعاءات داخل الخدمة | StateGraph: retrieve → generate |
| ذاكرة في متغير العملية | Checkpointer + `thread_id` معزول بالمستأجر |

### ماذا سنبني؟
- embeddings + تخزين متجهات (pgvector)
- سؤال/جواب من مستندات الـ workspace فقط
- citations بسيطة
- حفظ المحادثة
- رسم RAG على Agent Runtime
- ذاكرة قصيرة المدى عبر checkpoints

### خارج النطاق
- BM25/rerank المتقدم
- أدوات الوكيل وStore طويل المدى

### Definition of Done المتوقع
- [x] سؤال على مستند معروف يعيد جوابًا مع مصدر
- [x] العزل حسب workspace مستمر
- [x] مسار API واضح للمحادثة
- [x] المتابعة داخل نفس المحادثة تستخدم ذاكرة الخيط

---

## المرحلة 4 — Knowledge Plane للوكيل (Advanced RAG)

### هدف المرحلة بجملة واحدة
رفع استرجاع الوكيل إلى مستوى مؤسسي: أدلة أدق، رفض صريح، وأثر يمكن مراجعته قبل أن نسمح للوكيل بتنفيذ مهام.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| vector search فقط | Hybrid: dense + BM25 + RRF |
| أخذ أول نتائج كما هي | reranking |
| التلفيق عند الجهل | عقدة رفض عند ضعف الأدلة |
| لا تتبع | retrieval trace لكل سؤال |
| RAG منفصل عن الرسم | نفس `retrieve` داخل LangGraph، بجودة أعلى |

### ماذا سنبني؟
- الإبقاء على Dense retrieval الحالي
- Sparse retrieval (BM25) داخل حدود الـ Workspace
- دمج النتائج (RRF)
- Reranker
- عقدة قرار بعد الاسترجاع: توليد أو رفض
- وضع `strict` (مستندات فقط)
- تحسين citations وربطها بالأثر
- تسجيل الاسترجاع: الاستعلام، المرشحون، الدرجات، القرار

### لماذا قبل الأدوات؟
وكيل مؤسسي بلا أدلة جيدة ينفّذ مهامًا على معرفة ضعيفة. المرحلة 4 تجعل Knowledge Plane جديرًا بأن يصبح أداة في المرحلة 5.

### Definition of Done المتوقع
- [ ] سؤال داخل المعرفة يستشهد بمصدر صحيح بعد الدمج وإعادة الترتيب
- [ ] سؤال خارج المعرفة يُرفض بوضوح دون اختلاق
- [ ] أثر الاسترجاع قابل للمراجعة من الـ API أو السجل
- [ ] العزل حسب Workspace يبقى قائمًا في dense وsparse معًا

---

## المرحلة 5 — وكيل مؤسسي: ذاكرة طويلة + أدوات + موافقة

### هدف المرحلة بجملة واحدة
تحويل مرشد من «اسأل المستندات» إلى وكيل ينفّذ مهامًا داخل Workspace، بذاكرة عبر المحادثات، وأدوات مصرّح بها، وحدود، وموافقة بشرية.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| حلقة أدوات بلا هوية | نفس `LangGraphAgent` + `thread_id` الحالي |
| ذاكرة واحدة لكل شيء | فصل الخيط / السجل / المعرفة / Store |
| أدوات ترى كل المستندات | كل أداة تعيد فحص عضوية Workspace |
| أفعال خطرة تلقائيًا | interrupt وموافقة قبل الأداة الحساسة |
| إطار يخفي الحلقة | نفهم: خطّط → أداة → لاحظ → أجب |

### ماذا سنبني؟
- LangGraph Store لحقائق المستخدم والمساحة عبر المحادثات
- سجل أدوات في `app/core/langgraph/tools`
- أدوات أولية: `search_docs` (تستدعي Knowledge Plane)، `get_document_chunk`، `summarize_conversation`
- حلقة وكيل فوق الرسم الحالي، مع الإبقاء على مسار السؤال المباشر
- حد أقصى للخطوات وسجل تدقيق لكل استدعاء أداة
- موافقة بشرية (interrupt) قبل الأدوات الحساسة مثل إنشاء تذكرة داخلية
- MCP server يعرض `search_docs` بنفس قواعد العزل

### Definition of Done المتوقع
- [ ] حقيقة تُحفظ في Store وتظهر في محادثة لاحقة لنفس المستخدم داخل المساحة
- [ ] مهمة متعددة الخطوات تستدعي أداة واحدة على الأقل وتُوثَّق
- [ ] لا تجاوز لحد الخطوات
- [ ] أداة لا تعمل لمستخدم خارج الـ Workspace
- [ ] فعل حسّاس يتوقف حتى الموافقة

---

## المرحلة 6 — Evals + Cost + Observability

### هدف المرحلة بجملة واحدة
إثبات أن الاسترجاع والوكيل قابلان للقياس: جودة، تكلفة، وأثر تشغيل، لا مجرد انطباع demo.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| «يبدو جيدًا» | Golden set + مقاييس |
| تقييم الجواب فقط | تقييم الاسترجاع والرفض وخطوات الوكيل |
| لا ميزانية | daily budget لكل workspace |
| لا CI للجودة | quality gate يفشل عند التراجع |
| لوجات عشوائية | latency/tokens/cost + أثر الرسم |

### ماذا سنبني؟
- Golden set ≥ 30 سؤالًا، منها أسئلة رفض ومهام أدوات
- مقاييس: faithfulness, answer relevancy, citation accuracy, refusal correctness
- تقييم مسار الوكيل: الأداة الصحيحة، حد الخطوات، احترام العزل
- تتبع التكلفة والزمن لكل thread
- حد ميزانية يومي
- لوحة/تقرير مقاييس بسيط
- GitHub Action يفشل إذا انخفضت الجودة تحت عتبة

### Definition of Done المتوقع
- [ ] `eval` يعمل بأمر واحد
- [ ] الميزانية تُحترم
- [ ] CI gate موجود
- [ ] فشل العزل أو الرفض يظهر في التقرير لا في انطباع يدوي

---

## المرحلة 7 — منتج Demo جاهز

### هدف المرحلة بجملة واحدة
تحويل الوكيل المؤسسي إلى قصة محفظة: تشغيل واضح، واجهة للمسار الكامل، وقيود مذكورة بصدق.

### مبتدئ vs سنيور

| مبتدئ | سنيور |
|------|--------|
| مشروع بلا README واضح | تشغيل خلال دقائق + توثيق قرارات Runtime |
| إخفاء القيود | ذكر القيود بصدق |
| لا بيانات تجريبية | seed data واقعية |
| واجهة منفصلة عن الوكيل | Copilot يعرض المصادر والرفض والموافقة |

### ماذا سنبني؟
- إكمال الواجهة الحالية: رفع، شات، أعضاء، أثر الاسترجاع، موافقة الأدوات، مقاييس
- seed data (سياسات شركة وهمية)
- README احترافي + مخطط معماري للوكيل
- قائمة قيود صريحة
- قصة مقابلة جاهزة

### جملة المقابلة المستهدفة
> بنيت وكيل معرفة مؤسسيًا: Workspace isolation، LangGraph runtime بذاكرة خيط وStore، hybrid RAG مع رفض آمن، أدوات مضبوطة مع MCP وموافقة بشرية، وeval gates مع مراقبة تكلفة، عبر FastAPI وNext.js وDocker.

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
- `app/api/v1/health.py` — فحص الحياة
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
  → api/v1              (validation + status codes)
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
| `app/api/v1/documents.py` | endpoints |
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
أول RAG حقيقي: اسأل مستندات الـ workspace واحصل على جواب مع citations، عبر `LLMClient` (OpenAI SDK مع `base_url` للبوابة، وmock mode للاختبارات/دون مفتاح). بعدها صار السؤال يمر عبر LangGraph.

### مبتدئ vs سنيور (ما طبّقناه)
| العادة الضعيفة | ما نفذناه |
|----------------|-----------|
| لصق المستند كاملًا في الـ prompt | embed → cosine retrieval (top_k) → سياق محدود |
| SDK مزوّد داخل الـ routes | `LLMClient` فقط — تبديل النموذج من إعدادات الـ Workspace و`.env` |
| جواب بلا مصدر | `citations[]` مع chunk/document/snippet |
| لا محادثة | `conversations` + `messages` + tokens/latency |
| الاعتماد على API خارجي في الاختبارات | `LLM_MOCK_MODE=true` embeddings/إجابات حتمية |
| سلسلة دوال داخل الخدمة | `retrieve → generate` على LangGraph + checkpointer |

### Pipeline الفعلي
```text
Upload (Phase 2) → chunks → EmbeddingService → Vector(1536) على document_chunks
Ask → عضوية Workspace → حفظ رسالة المستخدم
    → thread_id → LangGraph retrieve/generate → checkpoint
    → حفظ جواب المساعد + citations
```

### الملفات الأساسية
| الملف | الدور |
|------|--------|
| `app/services/llm/service.py` | بوابة embeddings + completion |
| `app/services/llm/config.py` | حل نموذج الـ Workspace |
| `app/services/embedding_service.py` | تضمين chunks بعد الرفع |
| `app/services/rag_service.py` | ask flow + صلاحيات |
| `app/core/langgraph/graph.py` | `LangGraphAgent` |
| `app/core/langgraph/rag/` | state + nodes + compile |
| `app/core/prompts/rag.py` | موجه RAG وحد نافذة الذاكرة |
| `app/repositories/chunk_repository.py` | تحديث embeddings + cosine search |
| `app/repositories/conversation_repository.py` | محادثات/رسائل |
| `app/models/conversation.py` | جداول conversations + messages |
| `app/api/v1/conversations.py` | endpoints |
| `alembic/...0004_phase3...` | extension vector + عمود embedding + جداول الشات |
| `alembic/...0005_workspace_llm_settings...` | إعدادات النموذج لكل مساحة |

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
6. حالة الرسم في checkpoints؛ سجل الواجهة في `messages`
7. `thread_id` = `ws:{workspace_id}:user:{user_id}:conv:{conversation_id}`

### درس ظهر أثناء التنفيذ
- صورة الـ API القديمة لم تكن تحتوي `pgvector` → التطبيق يسقط عند import النموذج؛ الحل الدائم: إعادة بناء الصورة من `requirements.txt` المحدَّث.
- تعارض `UPLOAD_DIR` بين ملفات الاختبار → `tests/conftest.py` موحّد + `get_settings().upload_dir`.

### نتيجة التحقق
- Migration الحالية: `0005_workspace_llm_settings` بعد `0004_phase3`
- اختبارات: المسارات الحرجة تشمل ask + citations + عزل 403 + ذاكرة الخيط
- `/health` = ok

### طبقة Agent Runtime بعد المرحلة 3
قبل المرحلة 4 ثبّتنا أساس تشغيل الوكيل دون نسخ قالب الجلسات فوق منتج مرشد:
- `app/core/langgraph`: `LangGraphAgent` + checkpointer + RAG graph + سجل أدوات فارغ
- `app/core/prompts`: قوالب RAG
- `app/api/v1`: مسارات HTTP مع الإبقاء على العقود العامة (`/auth`, `/workspaces`)
- `app/services/llm`: البوابة والسجل وإعدادات المساحة
- `app/services/memory.py`: جسر سجل المنتج إلى رسائل LangGraph عند فراغ الـ checkpoint
- ذاكرة قصيرة المدى عبر PostgresSaver
- المتابعة داخل نفس المحادثة تستخدم الدور السابق في الاسترجاع ونافذة آخر الرسائل في التوليد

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

**المرحلة 4 — Knowledge Plane للوكيل**

عند البدء:
1. نشرح Hybrid (dense + BM25) + RRF + rerank + refusal كطبقة معرفة للوكيل، لا كسكربت RAG منفصل
2. نرفع جودة عقدة `retrieve` الحالية ونضيف قرار الرفض وأثر الاسترجاع
3. نبقي العزل والصلاحيات في الخدمة، والرسم ينفّذ فقط
4. نوثّق التنفيذ في القسم ب
