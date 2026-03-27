# Testing Log

This document tracks all testing activities for the AI Trainer application.

---

## Test Session: 2026-02-02

### Environment Setup

| Component | Status | URL/Port |
|-----------|--------|----------|
| PostgreSQL | ✅ Running | localhost:5432 |
| Redis | ✅ Running | localhost:6379 |
| Judge0 API | ✅ Running | localhost:2358 |
| Judge0 Workers | ✅ Running | (internal) |
| Backend (FastAPI) | ✅ Running | localhost:8000 |
| Frontend (Next.js) | ✅ Running | localhost:3000 |

---

## Issues Found & Fixed

### 1. Frontend Route Conflict

**Issue:** Next.js error on startup:
```
Error: You cannot use different slug names for the same dynamic path ('moduleId' !== 'sectionId').
```

**Cause:** Two different dynamic parameters at the same path level:
- `/courses/[courseId]/[sectionId]`
- `/courses/[courseId]/[moduleId]/project`

**Fix:** Restructured routes with explicit path segments:
- `/courses/[courseId]/sections/[sectionId]`
- `/courses/[courseId]/sections/[sectionId]/quiz`
- `/courses/[courseId]/modules/[moduleId]/project`

**Files Changed:**
- Created `sections/` and `modules/` directories
- Moved `[sectionId]` into `sections/`
- Moved `[moduleId]` into `modules/`
- Updated 10 internal links across 3 files

---

### 2. Missing Auth Endpoints

**Issue:** Frontend registration returned 404:
```
POST /api/v1/auth/register HTTP/1.1" 404 Not Found
```

**Cause:** Auth module was a placeholder with no router.

**Fix:** Created `/apps/backend/app/modules/auth/router.py` with:
- `POST /auth/register` - Create new user
- `POST /auth/login` - Authenticate and return JWT

**Files Changed:**
- Created `apps/backend/app/modules/auth/router.py`
- Updated `apps/backend/app/main.py` to include auth router

---

### 3. bcrypt/passlib Compatibility

**Issue:** Registration failed with:
```
password cannot be longer than 72 bytes, truncate manually if necessary
```

**Cause:** passlib has compatibility issues with bcrypt 5.x.

**Fix:** Replaced passlib with direct bcrypt usage.

**File Changed:** `apps/backend/app/utils/security.py`

**Before:**
```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
```

**After:**
```python
import bcrypt

def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")
```

---

### 4. Judge0 max_file_size Limit

**Issue:** Code execution returned 422:
```
{"max_file_size":["must be less than or equal to 4096"]}
```

**Cause:** Backend was setting `max_file_size` to 10240 (10KB), but Judge0 only allows up to 4096.

**Fix:** Reduced `max_output_size` from 10240 to 4096.

**File Changed:** `apps/backend/app/services/judge0.py`

---

### 5. Judge0 Sandbox (macOS Docker Limitation)

**Issue:** Code execution returns "Internal Error":
```
"message": "No such file or directory @ rb_sysopen - /box/script.py"
```

**Cause:** Docker Desktop on macOS doesn't support cgroups v1 (memory) required by Judge0's isolate sandbox.

**Status:** Known limitation. Judge0 works correctly on Linux. Options:
1. Use Linux server/VM for Judge0
2. Use public Judge0 API
3. Accept limitation for local macOS development

---

### 6. Frontend Not Passing JWT to API Calls

**Issue:** Frontend API calls returned 401 Unauthorized after login.

**Cause:** NextAuth session wasn't storing/passing the backend JWT token. The auth.ts extracted user info but didn't store the `access_token` from the backend login response.

**Fix:**
1. Updated `auth.ts` to store `accessToken` in the JWT token and session
2. Updated `types/next-auth.d.ts` to include `accessToken` type
3. Updated `hooks/use-api.ts` to pass token from session to API calls
4. Updated all dashboard pages to use session token in API calls

**Files Changed:**
- `apps/frontend/auth.ts`
- `apps/frontend/types/next-auth.d.ts`
- `apps/frontend/hooks/use-api.ts`
- `apps/frontend/app/(dashboard)/dashboard/courses/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/courses/[courseId]/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/courses/[courseId]/sections/[sectionId]/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/courses/[courseId]/sections/[sectionId]/quiz/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/courses/[courseId]/modules/[moduleId]/project/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/tutor/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/playground/page.tsx`
- `apps/frontend/app/(dashboard)/dashboard/progress/page.tsx`

---

### 7. SQLAlchemy Async Lazy Loading Error

**Issue:** Section page returned 500 error:
```
sqlalchemy.exc.MissingGreenlet: greenlet_spawn has not been called; can't call await_only() here.
```

**Cause:** The section endpoint accessed `section.quiz` which triggered lazy loading, but lazy loading doesn't work in async SQLAlchemy context.

**Fix:**
1. Added `get_with_quiz()` method to `SectionRepository` that eagerly loads the quiz relationship using `selectinload`
2. Updated the section endpoint to use this new method

**Files Changed:**
- `apps/backend/app/repositories/course.py`
- `apps/backend/app/modules/courses/router.py`

---

## API Test Results

### Authentication

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/auth/register` | POST | ✅ Pass | Creates user, returns profile |
| `/api/v1/auth/login` | POST | ✅ Pass | Returns JWT token (30 min expiry) |

**Test Commands:**
```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123", "name": "Test User"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123"}'
```

---

### Users

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/users/me` | GET | ✅ Pass | Returns current user profile |

**Test Command:**
```bash
curl http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer $TOKEN"
```

---

### Courses

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/courses` | GET | ✅ Pass | Lists published courses |
| `/api/v1/courses` | POST | ✅ Pass | Creates course (instructor only) |
| `/api/v1/courses/{id}` | PATCH | ✅ Pass | Updates course (publish, etc.) |
| `/api/v1/courses/{id}/modules` | POST | ✅ Pass | Creates module |
| `/api/v1/courses/modules/{id}/sections` | POST | ✅ Pass | Creates section |
| `/api/v1/courses/{id}/enroll` | POST | ✅ Pass | Enrolls student |
| `/api/v1/courses/enrollments/me` | GET | ✅ Pass | Lists user's enrollments |

**Test Data Created:**
- Course: "Python Fundamentals" (ID: `717a9d37-6067-4e30-b2a0-b94f2f6eeb6f`)
- Module: "Getting Started with Python" (ID: `32a6127f-f534-417c-be45-dc5756555e0f`)
- Section 1: "What is Python?" (ID: `b2880071-aac4-42be-bba5-36ce4636957b`)
- Section 2: "Variables and Data Types" (ID: `e0a40e95-40c6-41e0-9354-826c96b02fd8`)

---

### Quizzes

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/quizzes` | POST | ✅ Pass | Creates quiz for section |
| `/api/v1/quizzes/{id}` | GET | ✅ Pass | Returns quiz (no answers for students) |
| `/api/v1/quizzes/{id}/questions` | POST | ✅ Pass | Adds question to quiz |
| `/api/v1/quizzes/{id}/submit` | POST | ✅ Pass | Submits answers, returns graded results |

**Quiz Features Tested:**
- Multiple choice questions ✅
- Multi-select questions ✅
- Answer hiding for students ✅
- Automatic grading ✅
- Pass/fail determination (80% threshold) ✅
- Explanations shown in results ✅

**Test Data Created:**
- Quiz: "Python Basics Quiz" (ID: `680fb9b9-9fec-4e04-8bd1-aa0d6d09cc22`)
- Question 1: Multiple choice about Python type
- Question 2: Multi-select about Python features

**Sample Quiz Submission Result:**
```json
{
  "score": 100.0,
  "passed": true,
  "total_points_earned": 3,
  "total_points_possible": 3,
  "pass_threshold": 0.8
}
```

---

### Code Execution

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/execute/languages` | GET | ✅ Pass | Returns 13 supported languages |
| `/api/v1/execute/health` | GET | ✅ Pass | Judge0 API responding |
| `/api/v1/execute/run` | POST | ⚠️ Partial | API works, sandbox fails on macOS |

**Supported Languages:**
- Python 3.8.1, JavaScript (Node.js 12.14.0), TypeScript 3.7.4
- Java (OpenJDK 13.0.1), C (GCC 9.2.0), C++ (GCC 9.2.0)
- C# (Mono 6.6.0.161), Go 1.13.5, Rust 1.40.0
- Ruby 2.7.0, PHP 7.4.1, Bash 5.0.0, SQL (SQLite 3.27.2)

---

### AI Tutor

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| `/api/v1/tutor/rate-limit` | GET | ✅ Pass | Returns 50/day limit, usage tracking |
| `/api/v1/tutor/conversations` | POST | ✅ Pass | Creates conversation |
| `/api/v1/tutor/conversations` | GET | ✅ Pass | Lists user's conversations |
| `/api/v1/tutor/chat` | POST | ⚠️ Blocked | Requires valid Anthropic API key |

**Rate Limit Response:**
```json
{
  "daily_limit": 50,
  "used_today": 0,
  "remaining": 50,
  "resets_at": "2026-02-03T00:00:00Z"
}
```

---

## Test Users

| Email | Password | Role | Notes |
|-------|----------|------|-------|
| test@example.com | password123 | INSTRUCTOR | Course creator |
| student@example.com | password123 | STUDENT | For enrollment testing |
| danmorrie@gmail.com | (unknown) | STUDENT | Created via frontend |

---

## Test Data Created

### Course Structure
```
Python Fundamentals (717a9d37-6067-4e30-b2a0-b94f2f6eeb6f)
└── Module: Getting Started with Python (32a6127f-f534-417c-be45-dc5756555e0f)
    ├── Section: What is Python? (b2880071-aac4-42be-bba5-36ce4636957b)
    │   └── Quiz: Python Basics Quiz (680fb9b9-9fec-4e04-8bd1-aa0d6d09cc22)
    │       ├── Q1: Multiple choice - Python language type
    │       └── Q2: Multi-select - Python features
    ├── Section: Variables and Data Types (e0a40e95-40c6-41e0-9354-826c96b02fd8)
    └── Project: Hello World Project (9ec7d5f8-cfe8-4094-ae0d-97dc6a27e705)
        └── Test Case: Basic Output Test
```

### Tutor Conversation
- "Help with Python basics" (f4352c25-c1f9-4e00-aa74-fdd421d5322b)

---

## Completed Tests

### Frontend Flow (2026-02-02)
- [x] Login flow - student@example.com successfully logs in
- [x] Dashboard loads with user info
- [x] Courses page shows enrolled courses
- [x] Course detail page with modules/sections
- [x] Section content viewing
- [x] Quiz taking interface - questions display correctly
- [x] Quiz submission - both pass and fail scenarios tested
- [x] Quiz results with explanations

### Additional Frontend Tests (2026-02-03)
- [x] Progress page - shows enrollments with progress bars (33% after quiz pass)
- [x] Code playground - Monaco editor loads, language selection works
- [x] AI Tutor page - conversation list displays, chat UI works
- [x] Project workspace - instructions, starter code, test cases all display correctly

---

## Pending Tests

### Backend
- [ ] Quiz attempt history endpoint
- [ ] AI tutor with valid API key
- [ ] Rate limiting enforcement
- [ ] Error handling edge cases

### Frontend
- [x] ~~Registration flow~~ (tested via API)
- [x] ~~Login flow~~ ✅
- [x] ~~Course browsing and enrollment~~ ✅
- [x] ~~Section content viewing~~ ✅
- [x] ~~Quiz taking interface~~ ✅
- [x] ~~Code playground~~ ✅ (execution blocked by Judge0 macOS issue)
- [x] ~~AI tutor chat interface~~ ✅ (chat blocked by missing API key)
- [x] ~~Progress tracking page~~ ✅
- [x] ~~Project workspace~~ ✅ (submission blocked by Judge0 macOS issue)
- [ ] Responsive design on mobile

### Integration
- [x] ~~Full learning flow: Register → Enroll → Complete section → Pass quiz~~ ✅
- [ ] Quiz gating (can't proceed without passing)
- [ ] Project submission and grading (requires Linux/Judge0 fix)
- [ ] AI tutor context awareness (requires valid API key)

---

## Configuration Notes

### Environment Variables Required

**Backend (`apps/backend/.env`):**
```
DATABASE_URL=postgresql+asyncpg://ai_trainer:ai_trainer_dev@localhost:5432/ai_trainer
AUTH_SECRET=<generate with: openssl rand -base64 32>
ANTHROPIC_API_KEY=<valid Anthropic API key>
JUDGE0_URL=http://localhost:2358
REDIS_URL=redis://localhost:6379
```

**Frontend (`apps/frontend/.env.local`):**
```
AUTH_SECRET=<same as backend or generate new>
AUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## Commands Reference

### Start Services
```bash
# Start Docker services
docker compose up -d

# Start backend
cd apps/backend
source .venv/bin/activate
python -m uvicorn app.main:app --reload --port 8000

# Start frontend
cd apps/frontend
npm run dev
```

### Database
```bash
# Connect to database
docker exec -it ai_trainer_postgres psql -U ai_trainer

# Check tables
\dt

# Query users
SELECT email, role FROM users;
```

### Get Auth Token
```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])")
```
