# Murshid

Enterprise Knowledge Copilot — منتج تعليمي + محفظة مهنية، يُبنى على مراحل.

**المرحلة الحالية: 2 — Document Ingestion**  
**بيئة التشغيل الأساسية: Docker** (Python 3.12 داخل الحاوية + PostgreSQL 16)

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

---

## التشغيل السريع (Docker — الموصى به)

```powershell
docker compose up --build
```

ثم افتح:

- Health: http://127.0.0.1:8000/health
- Swagger docs: http://127.0.0.1:8000/docs

### ماذا يحدث عند الإقلاع؟

1. حاوية Postgres تصبح healthy
2. حاوية API تنفّذ `alembic upgrade head`
3. Uvicorn يعمل مع `--reload` (تعديل الملفات المحلية ينعكس مباشرة)

---

## المنافذ

| الخدمة | المنفذ على Windows | ملاحظات |
|--------|---------------------|---------|
| API | `8000` | http://127.0.0.1:8000 |
| Postgres (Docker) | `5433` | حتى لا يتعارض مع Postgres المحلي على `5432` |

---

## أوامر Docker المفيدة

```powershell
docker compose up --build          # تشغيل مع إعادة البناء
docker compose up -d               # تشغيل في الخلفية
docker compose ps                  # حالة الحاويات
docker compose logs -f api         # سجلات الـ API
docker compose logs -f db          # سجلات قاعدة البيانات
docker compose exec api python -V  # نسخة Python داخل الحاوية
docker compose down                # إيقاف وإزالة الحاويات
docker compose down -v             # إيقاف + حذف volume البيانات (حذر!)
```

---

## Migrations (Alembic)

> أسلوب سنيور: أي تغيير على الجداول عبر Alembic فقط، مع مراجعة الملف قبل التطبيق.

### الحالة الحالية

- `0001_baseline` → users + workspaces  
- `0002_phase1` → workspace_members + users.is_active  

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

```env
APP_NAME=Murshid
APP_ENV=docker
DEBUG=true

# من جهاز Windows إلى Postgres داخل Docker
DATABASE_URL=postgresql+psycopg://murshid:murshid@localhost:5433/murshid

JWT_SECRET=change-me-to-a-long-random-string
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
```

داخل حاوية `api`، Compose يستبدل `DATABASE_URL` تلقائيًا إلى:

```env
DATABASE_URL=postgresql+psycopg://murshid:murshid@db:5432/murshid
```

(لأن اسم المضيف داخل شبكة Docker هو `db`)

---

## الاختبارات

من الجهاز (venv المحلي) — إن كان مضبوطًا على نفس قاعدة البيانات:

```powershell
.\.venv\Scripts\activate
pytest -q
```

أو داخل Docker:

```powershell
docker compose exec api pytest -q
```

---

## تشغيل محلي بدون Docker (اختياري / احتياطي)

إذا احتجت الرجوع للتطوير على Python المحلي + Postgres المحلي:

```powershell
.\.venv\Scripts\activate
pip install -r requirements.txt
# عدّل DATABASE_URL في .env ليشير إلى Postgres المحلي
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

المسار الأساسي للمشروع الآن هو **Docker**.

---

## خارطة المراحل

| المرحلة | التركيز |
|--------:|---------|
| 0 | الهيكل + Alembic baseline |
| 1 | Auth + Workspaces + RBAC |
| 2 | Document ingestion (أنت هنا) |
| 3 | Basic RAG chat |
| 4 | Advanced RAG (hybrid + rerank + refusal) |
| 5 | Agents + MCP |
| 6 | Evals + cost + observability |
| 7 | تلميع + منتج جاهز للعرض |

---

## قواعد سنيور نلتزم بها

1. لا `create_all()` لمسار الإنتاج — Alembic فقط  
2. راجع كل migration مولَّد بـ `--autogenerate` قبل تطبيقه  
3. الأسرار في `.env` فقط (لا تُرفع إلى Git)  
4. Routes رفيعة — المنطق في Services — SQL في Repositories  
5. عزل بيانات الـ Workspace إلزامي قبل أي RAG لاحقًا  
