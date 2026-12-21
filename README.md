# Murshid

Enterprise Knowledge Agent — منتج تعليمي + محفظة مهنية، يُبنى على مراحل.

**المرحلة الحالية: 6 تقييم وتكلفة ومراقبة مكتملة — التالية: 7 منتج Demo**  
**التطوير اليومي: محلي** (venv + uvicorn) · **وقت الإطلاق: Docker Compose**

توثيق كل المراحل وشرح المنجز منها: [`PHASES.md`](./PHASES.md)

---

## ماذا يقدّم المشروع حتى الآن؟

### المرحلة 0
- هيكل FastAPI بطبقات نظيفة
- PostgreSQL + Alembic (بدون `create_all` عند الإقلاع)
- `GET /health`
- جداول أساسية: `users`, `workspaces`

### المرحلة 1
- تسجيل / دخول / `me` مع JWT
- تشفير كلمات المرور بـ bcrypt
- مساحات عمل (Workspaces) مع عزل الأعضاء
- أدوار: `admin` | `manager` | `member`
- طبقات: routes → services → repositories
- Migration: `0002_phase1`

### المرحلة 2
- رفع مستندات PDF/MD/TXT داخل Workspace
- استخراج نص + chunking
- حالات: `queued | processing | ready | failed`
- عزل المستندات حسب العضوية
- Migration: `0003_phase2`

### المرحلة 3
- Embeddings عبر OpenAI SDK + تخزين `Vector(1536)` (pgvector)
- محادثات RAG مع citations معزولة بـ workspace
- بوابة واحدة: `LLMClient` — و`LLM_MOCK_MODE` للاختبار دون مزوّد
- Agent Runtime: LangGraph checkpointer + `thread_id` لذاكرة المحادثة قصيرة المدى
- هيكل المجلدات: `api/v1` · `core/langgraph` · `core/prompts` · `services/llm`
- Migration: `0004_phase3` ثم `0005_workspace_llm_settings`

### المرحلة 4
- Knowledge Plane: إعادة صياغة الاستعلام، استرجاع dense + sparse (Postgres FTS)، دمج RRF، وإعادة ترتيب لفظية
- رفض عقدي داخل الرسم عند ضعف الدليل، مع رسالة ثابتة دون توليد
- أثر استرجاع محفوظ: الاستعلام، المرشحون، الدرجات، وقرار `generate` أو `refuse`
- citations تحمل درجة الدمج، وربط صفحة PDF يتبع الصفحة المصدر
- فهارس HNSW وGIN عبر Alembic `0006_phase4`
- Copilot يعرض الرفض والمصادر المستخدمة وأثر الاسترجاع

### المرحلة 5
- وكيل محادثة واحد يستدعي الأدوات، بلا موجّه كلمات مفتاحية
- Knowledge Plane أداة `search_docs` مع إعادة فحص عضوية Workspace داخل كل أداة
- Store لحقائق المستخدم عبر المحادثات داخل نفس المساحة
- حلقة وكيل محدودة بـ `AGENT_MAX_STEPS` مع سجل تدقيق لكل أداة
- `interrupt` قبل `create_internal_ticket`، والموافقة/الرفض عبر API وواجهة Copilot
- MCP `POST /mcp` يعرض `search_docs` بنفس العزل
- بث SSE للمسار والخطوات والجواب: `POST .../messages/stream`
- Migration: `0007_phase5`

### المرحلة 6
- تتبع التشغيل بـ `thread_id` وmetadata ثابتة، والتصدير إلى LangSmith فقط عند وجود مفتاح
- مجموعة ذهبية من 30 حالة في `evals/golden.json`
- أمر واحد: `python -m app.evals` يكتب `evals/last-report.json`
- تكلفة الدور تجمع كل استدعاءات المحادثة، والتضمين وMCP خارج الميزانية
- ميزانية يومية اختيارية بحدود UTC، والتجاوز يعيد 429 قبل حفظ السؤال
- تقرير `GET /workspaces/{id}/usage` وصفحة `/dashboard/usage`
- بوابة `.github/workflows/quality.yml` تشغّل pytest ثم أمر التقييم
- Migration: `0008_phase6`

الحدود المتبقية: التضمين وMCP خارج الميزانية، وحكم النموذج ليس في البوابة. التفاصيل في [`PHASES.md`](./PHASES.md). المرحلة التالية: منتج Demo جاهز.

---

## التشغيل اليومي (محلي — الموصى به أثناء التعلّم)

```powershell
# 1) Postgres + pgvector فقط (خفيف — بدون إعادة بناء صورة API)
docker compose up -d db

# 2) بيئة Python
.\.venv\Scripts\activate
pip install -r requirements.txt

# 3) ترحيل + تشغيل API من الجهاز
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

ثم افتح:

- Health: http://127.0.0.1:8000/health
- Swagger: http://127.0.0.1:8000/docs

> لماذا نبقي `db` في Docker؟ ليكون Postgres+pgvector جاهزًا بنفس بيانات التعلّم دون صراع مع تثبيتات Postgres المحلية.  
> صورة **api** لا نعيد بناءها يوميًا — هذا كان مصدر الإزعاج.

### وقت الإطلاق (Docker كامل)

```powershell
docker compose up --build
```

---

## هيكل الخلفية

```text
app/
  api/v1/                 # مسارات HTTP
  core/
    langgraph/            # LangGraphAgent + checkpoint + RAG graph + tools
    prompts/              # قوالب الموجهات
  models/                 # جداول SQLAlchemy
  schemas/                # عقود الطلب/الاستجابة
  repositories/           # الوصول لقاعدة البيانات
  services/
    llm/                  # بوابة النموذج + السجل + إعدادات Workspace
    memory.py             # جسر سجل المنتج إلى ذاكرة الخيط
  utils/
```

المسارات العامة بقيت كما هي (`/auth`, `/workspaces`, `/health`) حتى لا ينكسر عقد الـ BFF.

---

## المنافذ

| الخدمة | المنفذ على Windows | ملاحظات |
|--------|---------------------|---------|
| API (محلي أو Docker) | `8000` | http://127.0.0.1:8000 |
| Postgres (حاوية db) | `5433` | حتى لا يتعارض مع Postgres المحلي على `5432` |

---

## أوامر Docker المفيدة (للتطوير الخفيف / الإطلاق)

```powershell
docker compose up -d db            # قاعدة البيانات فقط (يوميًا)
docker compose up --build          # إطلاق كامل (API + DB)
docker compose ps
docker compose logs -f db
docker compose stop api            # أوقف حاوية API إن شغّلت محليًا
docker compose down                # إيقاف الحاويات
docker compose down -v             # إيقاف + حذف volume (حذر!)
```

---

## Migrations (Alembic)

> أسلوب سنيور: أي تغيير على الجداول عبر Alembic فقط، مع مراجعة الملف قبل التطبيق.

### الحالة الحالية

- `0001_baseline` → users + workspaces  
- `0002_phase1` → workspace_members + users.is_active  
- `0003_phase2` → documents + document_chunks  
- `0004_phase3` → pgvector embeddings + conversations/messages  
- `0005_workspace_llm_settings` → إعدادات النموذج لكل Workspace  
- `0006_phase4` → FTS + HNSW + أثر الاسترجاع  
- `0007_phase5` → تذاكر وموافقات وتدقيق أدوات وحقول مسار الرسالة  
- `0008_phase6` → تكلفة الرسالة التقديرية والميزانية اليومية للمساحة  


### أوامر الميقريشن داخل Docker (الموصى به)

```powershell
# عرض النسخة الحالية لقاعدة البيانات
docker compose exec api alembic current

# عرض التاريخ
docker compose exec api alembic history

# تطبيق كل الميقريشنات المعلقة
docker compose exec api alembic upgrade head

# الرجوع خطوة واحدة
docker compose exec api alembic downgrade -1

# توليد ميقريشن من تغيّر الـ Models (ثم راجع الملف يدويًا)
docker compose exec api alembic revision --autogenerate -m "وصف التغيير"
```

### ملاحظة مهمة

عند `docker compose up` يتم تشغيل `alembic upgrade head` تلقائيًا من `docker/entrypoint.sh`.  
الأمر اليدوي مفيد عندما تضيف migration جديد وأنت شغّال بالفعل.

---

## الاتصال بقاعدة البيانات

### من الطرفية

```powershell
docker compose exec db psql -U murshid -d murshid
```

داخل `psql`:

```sql
\dt
\d users
\d workspaces
\d workspace_members
SELECT * FROM users;
\q
```

### من pgAdmin (مثبت على الجهاز)

| الحقل | القيمة |
|------|--------|
| Host | `127.0.0.1` |
| Port | `5433` |
| Database | `murshid` |
| Username | `murshid` |
| Password | `murshid` |

---

## الـ Endpoints الرئيسية

| Method | Path | Auth |
|--------|------|------|
| GET | `/health` | لا |
| POST | `/auth/register` | لا |
| POST | `/auth/login` | لا |
| GET | `/auth/me` | نعم |
| POST | `/workspaces` | نعم |
| GET | `/workspaces` | نعم |
| GET | `/workspaces/{id}` | عضو |
| GET | `/workspaces/{id}/members` | عضو |
| POST | `/workspaces/{id}/members` | admin |
| PATCH | `/workspaces/{id}/members/{user_id}` | admin |
| DELETE | `/workspaces/{id}/members/{user_id}` | admin |
| POST | `/workspaces/{id}/documents` | عضو (multipart file) |
| GET | `/workspaces/{id}/documents` | عضو |
| GET | `/workspaces/{id}/documents/{doc_id}` | عضو |
| POST | `/workspaces/{id}/documents/{doc_id}/reprocess` | manager+ |
| DELETE | `/workspaces/{id}/documents/{doc_id}` | uploader أو admin |
| POST | `/workspaces/{id}/conversations` | عضو |
| GET | `/workspaces/{id}/conversations` | عضو |
| GET | `/workspaces/{id}/conversations/{cid}/messages` | عضو |
| POST | `/workspaces/{id}/conversations/{cid}/messages` | عضو (ask + citations) |
| GET | `/llm/providers` | نعم |
| GET | `/llm/models` | نعم |
| GET | `/workspaces/{id}/llm-settings` | عضو |
| PATCH | `/workspaces/{id}/llm-settings` | admin |

### تجربة سريعة للـ Auth

```http
POST /auth/register
Content-Type: application/json

{
  "email": "you@example.com",
  "password": "Password123",
  "full_name": "Your Name"
}
```

ثم استخدم:

```http
Authorization: Bearer <access_token>
```

---

## هيكل المشروع

```text
app/
  api/routes/       # Endpoints (رفيعة)
  api/deps.py       # JWT guard (مثل middleware)
  core/             # config, database, security, exceptions
  models/           # جداول SQLAlchemy
  schemas/          # عقود Pydantic (Request/Response)
  services/         # منطق العمل
  repositories/     # الوصول لقاعدة البيانات
alembic/
  versions/         # تاريخ الـ migrations (يُحفظ في Git)
docker/
  entrypoint.sh     # انتظار DB → migrate → تشغيل API
tests/
docker-compose.yml
Dockerfile
alembic.ini
.env / .env.example
```

---

## متغيرات البيئة المهمة (`.env`)

انسخ من المثال ثم عدّل:

```powershell
Copy-Item .env.example .env
```

أساسيات التطوير المحلي:

```env
APP_ENV=local
DATABASE_URL=postgresql+psycopg://murshid:murshid@localhost:5433/murshid
UPLOAD_DIR=./data/uploads
LLM_MOCK_MODE=true
LLM_MODEL=openai/gpt-4o-mini
EMBEDDING_MODEL=openai/text-embedding-3-small
```

---

## إعدادات الـ LLM (احترافيًا)

**مبدأ:** التفضيلات قابلة للتبديل من DB لكل Workspace. المفاتيح تُفضَّل في `.env`؛ ويمكن override لكل مساحة لـ OpenAI-compatible / Proxy (لا تُعاد في استجابة API — فقط `has_api_key`).

| الطبقة | ماذا تحتوي |
|--------|------------|
| `.env` | مفاتيح + `*_API_BASE` + افتراضيات |
| `workspace_llm_settings` | model / top_k / `api_base` / optional `api_key` |
| `LlmConfigService` | يدمج DB ← env |
| `app/services/llm/service.py` | يمرّر `base_url` + `api_key` إلى OpenAI SDK / LangChain |

```http
GET  /llm/providers
GET  /llm/models                 # ?kind=chat|embedding
GET  /workspaces/{id}/llm-settings
PATCH /workspaces/{id}/llm-settings   # admin
```

OpenAI-compatible (vLLM / LocalAI / …) حسب [التوثيق](https://docs.litellm.ai/docs/providers/openai_compatible):

```json
{
  "llm_model": "ag/gemini-2.5-flash-lite",
  "embedding_model": "ag/gemini-embedding-001",
  "api_base": "http://127.0.0.1:20128/v1",
  "api_key": "sk-local-or-dummy"
}
```

احفظ وأرسل اسم النموذج كما تعرضه البوابة: `ag/gemini-2.5-flash-lite`. Murshid يستدعي OpenAI SDK مع `base_url` الخاص بـ 9router، فيصل `model: ag/gemini-2.5-flash-lite` كما هو. التضمين على نفس البوابة: `ag/gemini-embedding-001` مع `EMBEDDING_DIMENSIONS=1536`. مسار السؤال يمر عبر LangGraph: rewrite → retrieve → decide → generate أو refuse.

LiteLLM Proxy حسب [التوثيق](https://docs.litellm.ai/docs/providers/litellm_proxy):

```json
{
  "llm_model": "litellm_proxy/your-model-name",
  "api_base": "http://127.0.0.1:4000",
  "api_key": "sk-proxy-key"
}
```

تضمين Google عبر بوابة OpenAI-compatible:

```env
GEMINI_API_KEY=your-google-ai-studio-key
EMBEDDING_MODEL=gemini/gemini-embedding-001
EMBEDDING_DIMENSIONS=1536
```

لا يوجد نموذج Google باسم embedding lite. المسار المباشر: `gemini/gemini-embedding-001` مع `GEMINI_API_KEY` و1536 بعد. مسار البوابة OpenAI-compatible: `ag/gemini-embedding-001` مع نفس `api_base` ومفتاح المساحة.

`LLM_MOCK_MODE=true` للتطوير بدون فاتورة.

---

## الواجهة (Next.js)

الفرونت في `frontend/` مبني على `next-shadcn-dashboard-starter`. ديموهات القالب المتبقية (`product`, `users`, `chat`, `overview`, `settings`) بقيت كما هي.

مسار البيانات يتبع نمط القالب:

```
المتصفح → service.ts → /api/<feature> → data.ts → FastAPI
```

- `proxy.ts` فحص متفائل لوجود كوكي الجلسة فقط
- `lib/dal.ts` يتحقق من التوكن عبر `GET /auth/me`
- JWT يبقى في كوكي `httpOnly` ولا يصل إلى JavaScript المتصفح
- صفحات Murshid: `/auth/sign-in`, `/dashboard/workspaces`, `/dashboard/documents`, `/dashboard/copilot`, `/dashboard/usage`, `/dashboard/settings/models`

```powershell
# Terminal 1 — API
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — UI
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

افتح `http://localhost:3000`. `BACKEND_URL` في `frontend/.env.local` يشير إلى FastAPI.

---

## الاختبارات

```powershell
.\.venv\Scripts\activate
pytest -q
python -m app.evals
```

---


## خارطة المراحل

| المرحلة | التركيز |
|--------:|---------|
| 0 | الهيكل + Alembic baseline |
| 1 | Auth + Workspaces + RBAC |
| 2 | Document ingestion |
| 3 | Basic RAG + أساس Agent Runtime (مكتملة ✅) |
| 4 | Knowledge Plane: hybrid + rerank + refusal + traces (مكتملة ✅) |
| 5 | وكيل مؤسسي: Store + أدوات + موافقة + MCP |
| 6 | Evals + cost + observability (مكتملة ✅) |
| 7 | تلميع + منتج جاهز للعرض |

---

## قواعد سنيور نلتزم بها

1. لا `create_all()` لمسار الإنتاج — Alembic فقط  
2. راجع كل migration مولَّد بـ `--autogenerate` قبل تطبيقه  
3. الأسرار في `.env` فقط (لا تُرفع إلى Git)  
4. Routes رفيعة — المنطق في Services — SQL في Repositories  
5. عزل بيانات الـ Workspace إلزامي في كل مسار RAG  
6. استدعاءات الـ LLM عبر `LLMClient` فقط — لا SDK مزوّد في الـ routes
7. حالة الرسم القابلة للحفظ تعيش في LangGraph checkpoints؛ سجل الواجهة يبقى في جدول `messages`
8. التبعيات الحية (`LLMClient`, المستودع, هوية المستأجر) تُمرَّر عبر runtime context  

