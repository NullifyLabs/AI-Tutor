# AI-Powered Programming Education Platform

## Current Status & Next Steps

**Status:** Phase 9 (Admin Features) complete and verified working.

**Last Session:** 2026-02-11

**Where We Left Off:**
- Implemented admin user management page
- Added user statistics dashboard
- Created search, filter, and CRUD operations for users
- Added new UI components (Select, Badge, Dialog)
- Verified admin role works (set user role to admin via SQL, re-login to refresh session)

**What's Working:**
- User authentication (email/password via Auth.js + backend JWT)
- Course browsing, enrollment, and progress tracking
- Section content viewing with navigation
- Quiz system with 3 question types, grading (pass/fail tested)
- Progress tracking page with completion percentages
- Code playground UI (Monaco editor)
- AI Tutor UI (conversation list, chat interface)
- Project workspace UI (instructions, starter code, test cases)
- Admin user management (stats, search, edit, roles, activate/deactivate) - **VERIFIED WORKING**

**Blocked by External Dependencies:**
- Code execution: Judge0 cgroups don't work on macOS Docker (works on Linux)
- AI Tutor chat: Requires valid Anthropic API key in `apps/backend/.env`

**How to Make a User Admin:**
```bash
docker compose exec postgres psql -U ai_trainer -d ai_trainer -c "UPDATE users SET role = 'admin' WHERE email = 'your-email@example.com';"
```
Then sign out and sign back in to refresh the session token.

**Next Session - Start Here:**
1. Add valid Anthropic API key to test AI tutor fully
2. Test on Linux for full Judge0/code execution functionality
3. Mobile responsive testing
4. Deploy to staging environment
5. Content management interface (Phase 10)

---

## Phase 9: Admin Features - Completed

**Completed:** 2026-02-05

### Admin User Management

- [x] User statistics endpoint (total, active, inactive, by role, new this week)
- [x] Enhanced user listing with search, role filter, status filter
- [x] Pagination with total count
- [x] Admin user update (name, email)
- [x] Role management with self-change prevention
- [x] Activate/deactivate accounts with self-protection
- [x] Admin-only navigation in sidebar
- [x] Admin page with conditional access

### New UI Components

- [x] Select dropdown component
- [x] Badge component for status/role indicators
- [x] Dialog modal component

---

## Phase 10: Polish & Testing - Detailed Plan

**Next Session - Start Here:**

### 1. Testing Priority (High → Low)

**A. Critical Path Testing**
- [ ] Test complete learning flow: Register → Enroll → Complete section → Pass quiz → Submit project
- [ ] Verify quiz gating works (can't access next section until quiz passed)
- [ ] Verify project grading (all test cases must pass)
- [ ] Test AI tutor context awareness (should know current section)
- [ ] Test admin user management (all CRUD operations)

**B. API Testing**
- [ ] Add pytest tests for critical endpoints (auth, quiz submission, project submission)
- [ ] Test rate limiting (tutor: 50/day, execution: 30/min)
- [ ] Test error handling (invalid inputs, missing resources, unauthorized access)
- [ ] Test admin endpoint authorization

**C. Edge Cases**
- [ ] Empty states (no courses, no enrollments, no messages)
- [ ] Long content handling (large code submissions, long tutor messages)
- [ ] Concurrent submissions (what if user submits twice quickly?)

### 2. Known Issues to Address

- [ ] Review tutor streaming error handling (network interruptions)
- [ ] Verify Monaco Editor loads correctly on slow connections
- [ ] Check mobile responsiveness on all dashboard pages
- [ ] Ensure proper cleanup when user unenrolls from course

### 3. UI/UX Polish

- [x] Add loading skeletons to admin page
- [ ] Add loading skeletons to all other data-fetching pages
- [ ] Improve error messages (user-friendly, actionable)
- [ ] Add success toasts for actions (enrolled, quiz passed, project submitted)
- [ ] Verify dark mode consistency across all components

### 4. Performance Checks

- [ ] Review database queries for N+1 issues
- [ ] Check frontend bundle size (Monaco Editor is large - verify lazy loading)
- [ ] Verify SSE streaming doesn't leak connections

### 5. Documentation

- [x] Update SETUP.md with admin routes
- [x] Update project.md with Phase 9 implementation
- [ ] Verify OpenAPI docs at /docs are complete and accurate
- [ ] Add sample data creation scripts for testing

### 6. Pre-Deployment Checklist

- [ ] All environment variables documented
- [ ] Database migrations are clean (single initial migration preferred)
- [ ] CORS settings ready for production domains
- [ ] Rate limits configured appropriately
- [ ] Error logging configured (Sentry integration optional)

---

**Files to Review First:**
1. `apps/backend/app/main.py` - All routers registered
2. `apps/frontend/app/(dashboard)/` - All dashboard pages
3. `apps/backend/app/modules/*/router.py` - API endpoints

**To Test Locally:**
```bash
# Terminal 1: Start infrastructure
docker compose up -d

# Terminal 2: Start backend
cd apps/backend
source .venv/bin/activate
alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000

# Terminal 3: Start frontend
cd apps/frontend
npm run dev
```

Then visit http://localhost:3000 and test the full flow.

**Implementation Phases (Proposed Order):**
1. Project Foundation (scaffolding, Docker, configs) ✅
2. Database & Backend Core (schema, FastAPI, auth verification) ✅
3. Frontend Core (Next.js, Auth.js, layouts) ✅
4. Course System (courses, modules, sections, enrollment) ✅
5. Quiz System (questions, attempts, scoring, gating) ✅
6. Code Execution (Judge0, Monaco, practice runs) ✅
7. Project Submissions (test cases, evaluation, grading) ✅
8. AI Tutor (Claude API, streaming, conversations) ✅
9. Admin Features (user management, stats, roles) ✅
10. Polish & Testing
11. Content Management
12. Gamification (future)
13. Deployment & Production

---

## Project Overview

A web-based AI-powered programming education platform where students learn programming through progressive stages, interactive lessons, quizzes, hands-on projects, and a context-aware AI tutor.

---

## Stage 0 – Approved Decisions

### User & Access Model
- **Authentication:** Email/password + Google OAuth
- **Roles:** Single role per user (student, instructor, admin)
- **Email verification:** Required before access
- **Organizations/cohorts:** Not in v1

### Course Structure & Progression
- **Progression:** Linear with gating
- **Quiz gating:** Must pass quiz (80%) to unlock next section
- **Project gating:** Must pass project to unlock next module
- **Concurrent enrollment:** Students can enroll in multiple courses
- **Course organization:** Multiple courses per language allowed

### Content & Languages
- **Initial language:** Python
- **Content format:** Text + images (no video in v1)
- **Interactive snippets:** Yes, inline "try it yourself" code within lessons

### Quizzes
- **Question types:** Multiple choice, multi-select, code output prediction
- **Pass threshold:** 80%
- **Retakes:** Unlimited
- **Timing:** Untimed

### Projects & Code Execution
- **File structure:** Single-file initially
- **Test visibility:** Hidden (only pass/fail per test shown)
- **Grading:** Pass/fail (all tests must pass)
- **Execution limits:** 5s time, 256MB memory
- **Practice runs:** Unlimited, separate "Submit" action for grading

### AI Tutor
- **Conversation history:** Persisted (last N messages, configurable)
- **Context awareness:** Auto-aware of current lesson/section
- **Rate limiting:** 50 messages/day (configurable)
- **Off-topic handling:** Gentle redirect, no hard block
- **Guardrails:** Must not give direct answers or final solutions

### Technical & Infrastructure
- **Repository:** Monorepo (`apps/frontend`, `apps/backend`)
- **Judge0:** Self-hosted (cost-effective at scale)
- **Deployment:** AWS or Railway for backend, Vercel for frontend
- **Initial users:** Internal testing

---

## Non-Goals (v1) – Future Consideration

These items are out of scope for v1 but noted for potential future phases:

| Item | Notes |
|------|-------|
| Mobile native apps | Web responsive sufficient for v1 |
| Real-time collaborative coding | Students work independently |
| Video lessons / live streaming | Text + code only initially |
| Social features | No forums, comments, peer review |
| Gamification (XP, levels, achievements) | Explicitly deferred per requirements |
| Internationalization (i18n) | English only |
| Offline mode | Requires internet |
| Payment/subscription system | All content free initially |
| Custom domains / multi-tenancy | No organization-level customization |
| SCORM/LTI integration | No LMS integration |
| CDN for static content | Evaluate CloudFront/Cloudflare in future phase |

---

## Technical Stack (Locked)

### Frontend
- Next.js (React framework)
- Auth.js (native integration)
- Monaco Editor
- Tailwind CSS
- Modular component architecture

### Backend
- Python
- FastAPI
- RESTful APIs

### AI Integration
- Anthropic Claude API
- Streaming responses
- Context-controlled prompting

### Code Execution
- Judge0 API (self-hosted)
- Sandboxed execution

### Database
- PostgreSQL
- Schema designed for future Supabase migration

### Authentication
- Auth.js (NextAuth) – native with Next.js
- Role-based access control

---

## Stage 1 – Architecture Decisions

### System Architecture
- **Pattern:** Modular monolith (single FastAPI service with clear internal module boundaries)
- **Module structure:** `/app/modules/auth`, `/app/modules/courses`, `/app/modules/execution`, `/app/modules/tutor`
- **Frontend:** Next.js hosted on Vercel
- **Backend:** FastAPI hosted on AWS/Railway
- **Database:** PostgreSQL (AWS RDS or Railway managed)
- **Code Execution:** Judge0 self-hosted alongside backend
- **AI Integration:** All Claude API calls proxied through backend (never direct from frontend)
- **Future extraction:** Modules designed with clear interfaces for potential service extraction later

### Responsibility Split
- **Frontend:** UI rendering, client state, Monaco integration, Auth.js, stream handling
- **Backend:** Auth verification, business logic, data operations, Judge0/Claude orchestration, rate limiting

---

## Stage 2 – Data Model Decisions

### Schema Design Principles
- **Primary keys:** UUIDs (Supabase migration compatibility)
- **Timestamps:** `created_at`, `updated_at` on all tables
- **Soft deletes:** Content tables use `deleted_at` (courses, modules, sections)
- **Hard deletes:** User-generated data (submissions, attempts) for GDPR
- **Flexible fields:** JSONB for quiz options, test results

### Core Entities
| Entity | Relationship |
|--------|--------------|
| Users | Central; roles: student, instructor, admin |
| Courses | Owned by instructor; has level, language |
| Modules | Belong to course; ordered by `order_index` |
| Sections | Belong to module; contain lesson content (Markdown) |
| Quizzes | One per section; contains questions |
| Projects | One per module; contains test cases |
| Enrollments | Many-to-many: User ↔ Course |
| Section Progress | Tracks quiz completion per user |
| Quiz Attempts | Multiple allowed; stores answers, score, passed |
| Project Submissions | Multiple allowed; stores code, test results |
| Conversations | AI tutor; linked to user and optionally section |
| Messages | Belong to conversation; role: user/assistant |

### Additional Decisions
- **Token counting:** Store per message (simplifies rate limiting)
- **Execution logs:** Store raw Judge0 responses in separate table (debuggability)
- **Content versioning:** Not in v1 (add if requested)
- **Module completion:** Computed via query initially (denormalize if slow)

### Auth.js Tables
Standard Auth.js tables (`accounts`, `sessions`, `verification_tokens`) integrated with `users` table.

### Gamification Extension Points
Schema designed to allow future addition of: `user_stats`, `achievements`, `user_achievements`, `xp_events`

---

## Stage 3 – AI Tutor Design

### Prompting Strategy
- **4-layer system prompt:** Identity/role → Behavioral rules → Dynamic context → Current state
- **Response strategies:** Socratic questioning, partial examples, concept redirection
- **Tone:** Friendly, encouraging, concise, appropriate to student level

### Context Control
- **Token budget:** ~4000-5000 tokens per request
- **Included context:** System prompt (~500), section summary (~300), conversation history (~2000), user code (up to 2000)
- **History management:** Last 10 messages + periodic summarization (every 15 messages)
- **Summarization model:** Claude Haiku (fast, cheap)

### Anti-Cheating Safeguards
- **Layer 1:** Prompt engineering (explicit rules in system prompt)
- **Layer 2:** Input sanitization (detect manipulation patterns, flag but don't block)
- **Layer 3:** Output validation (check for test case leakage, solution patterns)
- **Layer 4:** Rate limiting and monitoring (flag repeated manipulation attempts)

### Streaming Implementation
- **Protocol:** Server-Sent Events (SSE)
- **Backend:** FastAPI StreamingResponse with async generator
- **Frontend:** ReadableStream with progressive text rendering
- **Error handling:** Retry up to 3x, show partial response on failure

### Model Selection
- **Tutoring:** Claude Sonnet (quality/speed/cost balance)
- **Summarization:** Claude Haiku (fast, cheap)
- **Cost estimate:** ~$0.01-0.02 per conversation turn

### Additional Decisions
- **Conversation persistence:** Indefinite, but UI shows last 30 days
- **Code sharing:** Explicit only (student must share, not automatic)
- **Proactive hints:** Not in v1 (avoid complexity and annoyance)
- **Rate limits:** 50 messages/day, 5/minute

---

## Stage 4 – Backend API Design

### API Conventions
- **Style:** RESTful with `/api/v1/` prefix
- **Response format:** `{ data, error, meta }` envelope
- **Pagination:** Cursor-based (`?cursor=X&limit=20`)
- **Errors:** RFC 7807 Problem Details format
- **Documentation:** Auto-generated OpenAPI at `/docs`

### Authentication
- **Method:** JWT in Authorization header (Bearer token)
- **Verification:** Backend validates tokens issued by Auth.js
- **Role checks:** Dependency injection (`require_role("instructor", "admin")`)

### Endpoint Groups
| Group | Key Endpoints |
|-------|---------------|
| Users | `/users/me`, `/users/{id}` |
| Courses | CRUD, `/courses/{id}/enroll`, `/courses/{id}/progress` |
| Content | `/modules`, `/sections/{id}` (with lock status) |
| Quizzes | `/sections/{id}/quiz`, `/sections/{id}/quiz/attempt` |
| Projects | `/modules/{id}/project`, `/modules/{id}/project/submit` |
| Execution | `/execute` (practice runs) |
| Tutor | `/conversations`, `/conversations/{id}/messages` (SSE) |

### Judge0 Integration
- **Pattern:** Polling-based (simpler than webhooks for v1)
- **Test execution:** Sequential (predictable resource usage)
- **Limits:** 5s timeout, 256MB memory

### Rate Limiting
| Category | Limit |
|----------|-------|
| General API | 100/minute |
| Code execution | 30/minute |
| AI tutor | 50/day |
| Quiz attempts | 10/quiz/hour |
| Project submissions | 20/project/hour |

### Module Structure
Organized by domain: `modules/auth`, `modules/users`, `modules/courses`, `modules/quizzes`, `modules/projects`, `modules/execution`, `modules/tutor`

---

## Stage 5 – Frontend Architecture

### Project Structure
- **Routing:** Next.js App Router with grouped routes `(auth)`, `(dashboard)`
- **Components:** Feature-based organization under `components/features/`
- **UI primitives:** shadcn/ui style (unstyled, composable)

### State Management
| State Type | Solution |
|------------|----------|
| Server state | TanStack Query (caching, invalidation) |
| Client state | Zustand (editor content, tutor panel) |
| Form state | React Hook Form + Zod |
| URL state | Next.js router |
| Auth state | Auth.js + Context |

### Monaco Editor
- **Loading:** Lazy loaded with `next/dynamic` (SSR disabled)
- **Configuration:** Dark theme, 14px font, no minimap, word wrap
- **Keyboard shortcuts:** Cmd+Enter (run), Cmd+Shift+Enter (submit)

### Key Components
| Component | Purpose |
|-----------|---------|
| CourseNavSidebar | Module/section navigation with progress |
| LessonContent | Markdown renderer with interactive code snippets |
| QuizContainer | Question cards with instant feedback |
| ProjectWorkspace | Split pane: Monaco editor + output panel |
| TutorPanel | Slide-out chat with streaming messages |

### Responsive Design
- **Mobile:** Stacked layouts, bottom sheet navigation, full-screen tutor
- **Desktop:** Sidebar navigation, split panes, slide-out tutor panel

### Additional Decisions
- **Theme:** Dark mode only for v1
- **Keyboard shortcuts:** Cmd+Enter (run), Cmd+Shift+Enter (submit), Cmd+K (tutor)
- **Accessibility:** Best-effort for v1, WCAG AA goal for public launch

### Key Libraries
Next.js 14+, Tailwind CSS, shadcn/ui, TanStack Query, Zustand, React Hook Form, @monaco-editor/react, react-markdown, Lucide React

---

## Stage 6 – Code Execution & Evaluation

### Judge0 Configuration
- **Deployment:** Self-hosted via Docker alongside backend
- **Sandbox:** isolate (same as International Olympiad in Informatics)
- **Network:** Disabled in sandbox
- **Workers:** Configurable based on load

### Resource Limits
| Resource | Limit |
|----------|-------|
| CPU time | 5 seconds |
| Memory | 256 MB |
| Output size | 10 KB |
| Code size | 64 KB |
| Processes | 30 max |

### Security Layers
1. **Judge0 sandbox:** Process isolation, filesystem isolation, syscall restrictions
2. **Input validation:** Size limits, language restrictions
3. **Rate limiting:** 30 executions/minute per user
4. **Monitoring:** Log suspicious patterns (don't block)

### Execution Workflows
- **Practice runs:** Direct execution, return stdout/stderr
- **Project submissions:** Run against all hidden test cases sequentially

### Output Comparison
- **Default mode:** Ignore trailing whitespace
- **Other modes available:** Exact, ignore all whitespace, numeric tolerance, unordered lines

### Test Case Design
- **Structure:** name, input, expected_output, is_hidden, order_index
- **Visibility:** All hidden (show only pass/fail + test name)
- **Grading:** All tests must pass (no partial credit in v1)

### Feedback to Students
- Pass/fail status per test (name only, no details)
- Sanitized error messages for runtime errors
- Clear messages for timeout/memory exceeded

### Logging
- **Execution logs:** 30-day retention
- **Code storage:** Hash only in logs, full code in submissions table

### Additional Decisions
- **Partial credit:** Not in v1 (all tests equal weight)
- **Plagiarism detection:** Not in v1 (add for public launch)
- **Compilation errors:** Will show distinctly when compiled languages added

---

## Stage 7 – Deployment & Scaling

### Environment Strategy
| Environment | Frontend | Backend | Database |
|-------------|----------|---------|----------|
| Local | Next.js dev | uvicorn | Docker Postgres |
| Preview | Vercel preview | Railway preview | Shared |
| Staging | Vercel | Railway | Railway dedicated |
| Production | Vercel | Railway | Railway dedicated |

### Infrastructure
- **Frontend:** Vercel (auto-deploy from main)
- **Backend:** Railway (auto-deploy from main)
- **Database:** Railway PostgreSQL
- **Judge0:** Railway (Docker, self-hosted)
- **CI/CD:** GitHub Actions (lint, test, deploy)

### Secrets Management
- Platform environment variables (Vercel/Railway)
- `.env.local` for local development (gitignored)
- Required: DATABASE_URL, AUTH_SECRET, ANTHROPIC_API_KEY, GOOGLE_CLIENT_ID/SECRET

### Cost Estimates
| Phase | Monthly Cost |
|-------|--------------|
| Internal testing | ~$30 |
| Beta (10-100 users) | ~$145 |
| Public (100-1000 users) | ~$425 |

### Monitoring
- Vercel Analytics (frontend)
- Railway Metrics (backend/DB)
- Sentry free tier (error tracking)

### Additional Decisions
- **Custom domain:** Platform defaults for internal; custom domain for beta
- **Email:** Defer for internal testing (auto-verify); Resend for beta
- **Backups:** Railway automatic daily + weekly manual exports

---

## Development Stages (Planning)

- [x] Stage 0 – Clarification & Assumptions
- [x] Stage 1 – High-Level Architecture
- [x] Stage 2 – Data Model & Schema Design
- [x] Stage 3 – AI Tutor Design
- [x] Stage 4 – Backend API Design
- [x] Stage 5 – Frontend Architecture
- [x] Stage 6 – Code Execution & Evaluation
- [x] Stage 7 – Deployment & Scaling Considerations

---

## Implementation Progress

### Phase 1: Project Foundation ✅

**Completed:** 2026-01-30

**What was built:**

| Component | Description |
|-----------|-------------|
| Monorepo structure | `apps/backend` and `apps/frontend` directories |
| Docker Compose | PostgreSQL, Redis, Judge0 (with workers and separate DB) |
| Backend scaffolding | FastAPI app with Pydantic settings, CORS, health check |
| Backend modules | 7 placeholder modules (auth, users, courses, quizzes, projects, execution, tutor) |
| Frontend scaffolding | Next.js 15, React 19, TypeScript, Tailwind CSS |
| State management | Zustand stores (editor, tutor panel) |
| API client | Typed fetch wrapper with error handling |
| Route groups | `(auth)` and `(dashboard)` layouts |
| Linting/Formatting | Ruff (backend), ESLint + Prettier (frontend) |
| Environment templates | `.env.example` files at root, backend, and frontend |

**Key files created:**

```
AI_Trainer/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── apps/
│   ├── backend/
│   │   ├── pyproject.toml
│   │   ├── ruff.toml
│   │   ├── .env.example
│   │   └── app/
│   │       ├── config.py
│   │       ├── main.py
│   │       └── modules/{auth,users,courses,quizzes,projects,execution,tutor}/
│   └── frontend/
│       ├── package.json
│       ├── tsconfig.json
│       ├── next.config.ts
│       ├── tailwind.config.ts
│       ├── eslint.config.mjs
│       ├── .prettierrc
│       ├── .env.example
│       ├── app/{layout,page,globals}.tsx
│       ├── app/(auth)/layout.tsx
│       ├── app/(dashboard)/layout.tsx
│       └── lib/{utils,api,stores}.ts
```

---

### Phase 2: Database & Backend Core ✅

**Completed:** 2026-01-30

**What was built:**

| Component | Description |
|-----------|-------------|
| SQLAlchemy models | 16 models covering all entities (User, Course, Module, Section, Quiz, Project, etc.) |
| Base mixins | TimestampMixin, SoftDeleteMixin, UUIDPrimaryKeyMixin for DRY model definitions |
| Auth.js models | Account, Session, VerificationToken for Auth.js compatibility |
| Alembic setup | Migration configuration with async support |
| Database layer | Async connection pooling, session management |
| Repository pattern | BaseRepository with CRUD operations, UserRepository with specialized queries |
| JWT middleware | Token verification, role-based access control (require_role decorator) |
| User endpoints | `/users/me`, `/users/{id}`, role management, user listing (admin) |
| Schemas | Pydantic schemas for API request/response validation |
| Security utils | Password hashing with bcrypt |
| Test setup | Pytest fixtures with async database support |

**Key files created:**

```
apps/backend/
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── script.py.mako
└── app/
    ├── database.py
    ├── models/
    │   ├── base.py          # Mixins
    │   ├── user.py          # User, UserRole
    │   ├── auth.py          # Account, Session, VerificationToken
    │   ├── course.py        # Course, Module, Section
    │   ├── quiz.py          # Quiz, QuizQuestion, QuizAttempt
    │   ├── project.py       # Project, TestCase, ProjectSubmission
    │   ├── progress.py      # Enrollment, SectionProgress
    │   ├── tutor.py         # Conversation, Message
    │   └── execution.py     # ExecutionLog
    ├── repositories/
    │   ├── base.py          # BaseRepository (generic CRUD)
    │   └── user.py          # UserRepository
    ├── middleware/
    │   └── auth.py          # JWT verification, role checks
    ├── schemas/
    │   ├── common.py        # ApiResponse, ApiError, PaginatedResponse
    │   └── user.py          # User schemas
    ├── utils/
    │   └── security.py      # Password hashing
    ├── modules/users/
    │   └── router.py        # User API endpoints
    └── tests/
        └── conftest.py      # Pytest fixtures
```

**Database entities (16 models):**

| Model | Purpose |
|-------|---------|
| User | Central user entity with roles |
| Account | OAuth provider accounts (Auth.js) |
| Session | User sessions (Auth.js) |
| VerificationToken | Email verification (Auth.js) |
| Course | Top-level learning container |
| Module | Chapter within a course |
| Section | Lesson within a module |
| Quiz | One quiz per section |
| QuizQuestion | Individual quiz questions |
| QuizAttempt | User's quiz attempts |
| Project | One project per module |
| TestCase | Hidden test cases for projects |
| ProjectSubmission | User's code submissions |
| Enrollment | User ↔ Course relationship |
| SectionProgress | Tracks section/quiz completion |
| Conversation | AI tutor conversation |
| Message | Individual tutor messages |
| ExecutionLog | Judge0 execution logs |

---

### Phase 3: Frontend Core ✅

**Completed:** 2026-01-30

**What was built:**

| Component | Description |
|-----------|-------------|
| Auth.js v5 | Google OAuth + Credentials providers, JWT session strategy |
| Middleware | Route protection, redirects for authenticated/unauthenticated users |
| Providers | SessionProvider, QueryProvider (TanStack Query), combined Providers wrapper |
| UI Components | Button (5 variants, 3 sizes, loading state), Input (with label/error), Card (6 sub-components) |
| Landing Page | Hero section, features grid, header, footer |
| Auth Pages | Login (email/password + Google), Register (with validation) |
| Dashboard | Welcome page with stats cards and course recommendations |
| Dashboard Nav | Sidebar navigation with user info and sign out |
| Placeholder Pages | Courses listing, Progress tracking, AI Tutor chat interface |
| API Hooks | useApiQuery, useApiMutation, useCurrentUser, useCourses, useCourse |
| Type Extensions | Extended NextAuth Session/JWT types for id and role |

**Key files created:**

```
apps/frontend/
├── auth.ts                           # NextAuth v5 configuration
├── middleware.ts                     # Route protection
├── types/next-auth.d.ts             # Type extensions
├── components/
│   ├── providers/
│   │   ├── session-provider.tsx
│   │   ├── query-provider.tsx
│   │   └── index.tsx                # Combined Providers
│   ├── layouts/
│   │   └── dashboard-nav.tsx        # Sidebar navigation
│   └── ui/
│       ├── button.tsx
│       ├── input.tsx
│       ├── card.tsx
│       └── index.ts
├── hooks/
│   ├── use-api.ts                   # TanStack Query hooks
│   └── index.ts
├── app/
│   ├── page.tsx                     # Landing page
│   ├── layout.tsx                   # Root layout with Providers
│   ├── api/auth/[...nextauth]/route.ts
│   ├── (auth)/
│   │   ├── layout.tsx
│   │   ├── login/page.tsx
│   │   └── register/page.tsx
│   └── (dashboard)/
│       ├── layout.tsx
│       └── dashboard/
│           ├── page.tsx             # Dashboard home
│           ├── courses/page.tsx
│           ├── progress/page.tsx
│           └── tutor/page.tsx
└── lib/
    └── api.ts                       # Updated API client
```

---

### Phase 4: Course System ✅

**Completed:** 2026-01-30

**What was built:**

| Component | Description |
|-----------|-------------|
| Course schemas | CRUD schemas for courses, modules, sections, enrollments, progress |
| Course repository | CourseRepository, ModuleRepository, SectionRepository, EnrollmentRepository |
| Course API | Full CRUD for courses, modules, sections + enrollment + progress endpoints |
| Course listing page | Browse courses, enroll, view enrolled courses |
| Course detail page | View modules/sections, progress bar, start learning |
| Section page | Content viewer with prev/next navigation |
| Progress page | Enrollment tracking, progress bars per course |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/courses` | GET | List published courses |
| `/courses` | POST | Create course (instructor) |
| `/courses/my-courses` | GET | Instructor's courses |
| `/courses/{id}` | GET/PATCH/DELETE | Course CRUD |
| `/courses/{id}/modules` | GET/POST | Module list/create |
| `/courses/modules/{id}` | GET/PATCH/DELETE | Module CRUD |
| `/courses/modules/{id}/sections` | GET/POST | Section list/create |
| `/courses/sections/{id}` | GET/PATCH/DELETE | Section CRUD |
| `/courses/{id}/enroll` | POST/DELETE | Enroll/unenroll |
| `/courses/enrollments/me` | GET | User's enrollments |
| `/courses/{id}/progress` | GET | Course progress |

**Key files created:**

```
apps/backend/app/
├── schemas/course.py           # Course/Module/Section/Enrollment schemas
├── repositories/course.py      # 4 repositories
└── modules/courses/router.py   # All course endpoints

apps/frontend/app/(dashboard)/dashboard/
├── courses/
│   ├── page.tsx                # Course listing
│   ├── [courseId]/
│   │   ├── page.tsx            # Course detail
│   │   └── [sectionId]/
│   │       └── page.tsx        # Section viewer
└── progress/
    └── page.tsx                # Updated with real data
```

---

### Phase 5: Quiz System ✅

**Completed:** 2026-02-01

**What was built:**

| Component | Description |
|-----------|-------------|
| Quiz schemas | Pydantic schemas for quizzes, questions, attempts, results |
| Quiz repository | QuizRepository, QuizQuestionRepository, QuizAttemptRepository, SectionProgressRepository |
| Quiz API | 12 endpoints for quiz CRUD, questions, submissions, attempts |
| Quiz grading | Automatic scoring with 80% pass threshold |
| Section progress | Track quiz completion, update course progress |
| Quiz page | Interactive quiz taking interface with question navigation |
| Results page | Detailed results with correct/incorrect answers and explanations |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/quizzes` | POST | Create quiz for section |
| `/quizzes/{id}` | GET | Get quiz with questions (no answers) |
| `/quizzes/{id}/with-answers` | GET | Get quiz with answers (instructor) |
| `/quizzes/{id}` | PATCH | Update quiz |
| `/quizzes/{id}` | DELETE | Delete quiz |
| `/quizzes/{id}/questions` | POST | Add question to quiz |
| `/quizzes/questions/{id}` | PATCH | Update question |
| `/quizzes/questions/{id}` | DELETE | Delete question |
| `/quizzes/{id}/submit` | POST | Submit answers and get results |
| `/quizzes/{id}/attempts` | GET | Get attempt history |
| `/quizzes/{id}/attempts/{id}` | GET | Get attempt details |
| `/quizzes/section/{id}/status` | GET | Get section quiz status |

**Question types supported:**
- Multiple choice (single answer)
- Multi-select (multiple correct answers)
- Code output (predict program output)

**Key files created:**

```
apps/backend/app/
├── schemas/quiz.py              # Quiz/Question/Attempt schemas
├── repositories/quiz.py         # 4 repositories
└── modules/quizzes/
    ├── __init__.py
    └── router.py                # 12 quiz endpoints

apps/frontend/app/(dashboard)/dashboard/courses/
└── [courseId]/[sectionId]/
    ├── page.tsx                 # Updated: links to quiz
    └── quiz/
        └── page.tsx             # Quiz taking + results UI
```

**Features:**
- Unlimited retakes
- Progress bar showing answered questions
- Previous/next navigation
- Immediate feedback with explanations
- Try again option if failed
- Section automatically marked complete when quiz passed

---

### Phase 6: Code Execution ✅

**Completed:** 2026-02-01

**What was built:**

| Component | Description |
|-----------|-------------|
| Execution schemas | Pydantic schemas for requests, responses, Judge0 status codes |
| Judge0 service | Async API client with polling, base64 encoding, error handling |
| Execution repository | ExecutionLogRepository for tracking all code executions |
| Execution API | 7 endpoints for running code and checking results |
| Monaco Editor | Lazy-loaded code editor with syntax highlighting |
| Output panel | Execution results display with status coloring |
| Code playground | Practice page with language selection and stdin support |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/execute/languages` | GET | List supported languages |
| `/execute/run` | POST | Execute code (sync, wait for result) |
| `/execute/submit` | POST | Submit code (async, returns token) |
| `/execute/status/{token}` | GET | Check execution status |
| `/execute/result/{token}` | GET | Get full execution result |
| `/execute/history` | GET | Get user's execution history |
| `/execute/health` | GET | Check Judge0 availability |

**Supported languages:**
- Python 3.8.1
- JavaScript (Node.js 12.14.0)
- TypeScript 3.7.4
- Java (OpenJDK 13.0.1)
- C (GCC 9.2.0)
- C++ (GCC 9.2.0)
- Go 1.13.5
- Rust 1.40.0

**Key files created:**

```
apps/backend/app/
├── schemas/execution.py         # Execution schemas + Judge0 status codes
├── services/
│   ├── __init__.py
│   └── judge0.py                # Judge0 API client
├── repositories/execution.py    # Execution log repository
└── modules/execution/
    └── router.py                # 7 execution endpoints

apps/frontend/
├── components/code/
│   ├── code-editor.tsx          # Monaco Editor wrapper
│   ├── output-panel.tsx         # Execution output display
│   └── index.ts
└── app/(dashboard)/dashboard/playground/
    └── page.tsx                 # Code playground page
```

**Features:**
- Monaco Editor with dark theme, line numbers, bracket matching
- Keyboard shortcut: Ctrl+Enter to run code
- Stdin input support for interactive programs
- Execution metrics (time in ms, memory in MB)
- Color-coded status (green for success, red for errors)
- Compilation error display for compiled languages
- Code templates for each language
- Execution history logging for debugging

**Resource limits:**
- Time limit: 5 seconds
- Memory limit: 256 MB
- Output limit: 10 KB
- Code size limit: 64 KB

---

### Phase 7: Project Submissions ✅

**Completed:** 2026-02-01

**What was built:**

| Component | Description |
|-----------|-------------|
| Project schemas | Pydantic schemas for projects, test cases, submissions, results |
| Project repositories | ProjectRepository, TestCaseRepository, ProjectSubmissionRepository |
| Project API | 12 endpoints for project CRUD, test cases, and submissions |
| Output comparison | 5 comparison modes (exact, ignore whitespace, unordered, numeric) |
| Project workspace | Full-featured editor with test results and submission history |
| Course integration | Module project links in course detail page |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/projects` | POST | Create project for module |
| `/projects/{id}` | GET | Get project (student view, no expected outputs) |
| `/projects/{id}/full` | GET | Get project with full test case details (instructor) |
| `/projects/{id}` | PATCH | Update project |
| `/projects/{id}` | DELETE | Delete project |
| `/projects/{id}/test-cases` | POST | Add test case to project |
| `/projects/test-cases/{id}` | PATCH | Update test case |
| `/projects/test-cases/{id}` | DELETE | Delete test case |
| `/projects/{id}/submit` | POST | Submit code for grading |
| `/projects/{id}/submissions` | GET | Get submission history |
| `/projects/{id}/submissions/{id}` | GET | Get submission details |
| `/projects/module/{id}/status` | GET | Get module project status |

**Output comparison modes:**
- `exact` - Byte-for-byte match
- `ignore_trailing_whitespace` - Default, trims trailing whitespace
- `ignore_all_whitespace` - Removes all whitespace before comparison
- `unordered_lines` - Lines can be in any order
- `numeric_tolerance` - Allows small floating-point differences

**Key files created:**

```
apps/backend/app/
├── schemas/project.py           # Project/TestCase/Submission schemas
├── repositories/project.py      # 3 repositories
└── modules/projects/
    └── router.py                # 12 project endpoints

apps/frontend/app/(dashboard)/dashboard/courses/
├── [courseId]/
│   ├── page.tsx                 # Updated: project links in modules
│   └── [moduleId]/project/
│       └── page.tsx             # Project workspace page
```

**Features:**
- Hidden test cases show pass/fail only (no expected output)
- Visible test cases show actual vs expected on failure
- Submission history with pass/fail counts
- Sequential test execution against all test cases
- Keyboard shortcut: Ctrl+Shift+Enter to submit
- Starter code support for scaffolding
- Per-project language configuration

---

### Phase 8: AI Tutor ✅

**Completed:** 2026-02-01

**What was built:**

| Component | Description |
|-----------|-------------|
| Tutor schemas | Pydantic schemas for conversations, messages, chat requests/responses |
| Claude service | Async API client with streaming and non-streaming modes |
| Tutor repository | ConversationRepository, MessageRepository with rate limiting support |
| Tutor API | 8 endpoints for conversations, chat, and rate limiting |
| Context building | Dynamic system prompt with section/module/course context |
| Anti-cheating | Guardrails in system prompt to guide without giving answers |
| Chat interface | Full-featured UI with streaming, conversation history sidebar |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/tutor/conversations` | GET | List user's conversations |
| `/tutor/conversations` | POST | Create new conversation |
| `/tutor/conversations/{id}` | GET | Get conversation with messages |
| `/tutor/conversations/{id}` | PATCH | Update conversation title |
| `/tutor/conversations/{id}` | DELETE | Delete conversation |
| `/tutor/rate-limit` | GET | Get daily rate limit status |
| `/tutor/chat` | POST | Send message, get non-streaming response |
| `/tutor/chat/stream` | POST | Send message, get SSE streaming response |

**Key files created:**

```
apps/backend/app/
├── schemas/tutor.py             # Tutor schemas
├── services/claude.py           # Claude API client
├── repositories/tutor.py        # Conversation/Message repositories
└── modules/tutor/
    ├── __init__.py
    └── router.py                # 8 tutor endpoints

apps/frontend/app/(dashboard)/dashboard/tutor/
└── page.tsx                     # Full chat interface with streaming
```

**Features:**
- Real-time streaming responses via Server-Sent Events (SSE)
- Conversation persistence with message history
- Context-aware prompts (includes section content when linked)
- Daily rate limiting (default: 50 messages/day)
- Conversation history sidebar with quick access
- Suggestion buttons for new users
- Anti-cheating guardrails (guides thinking, doesn't give answers)
- Token tracking per message (input/output tokens)
- Automatic conversation creation on first message

**AI Tutor Behavior:**
- Explains concepts with appropriate analogies
- Guides debugging through questions
- Never provides complete solutions
- Respects student's current learning level
- Stays focused on programming topics

---

### Phase 9: Admin Features ✅

**Completed:** 2026-02-05

**What was built:**

| Component | Description |
|-----------|-------------|
| User schemas | AdminUserUpdate, UserStats, UserListWithTotal for admin operations |
| User repository | search_users, get_stats, update_user_admin methods |
| User API | Enhanced list with filters, stats endpoint, admin update, activate/deactivate |
| UI components | Select dropdown, Badge status indicators, Dialog modal |
| Admin hooks | useAdminUsers, useUserStats, useUpdateUser, useUpdateUserRole, useActivateUser, useDeactivateUser |
| Admin page | Full user management at /dashboard/admin/users |
| Conditional nav | Admin-only navigation items in sidebar |

**Backend endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/users` | GET | Enhanced: search, role, is_active filters, returns total count |
| `/users/stats` | GET | User statistics (total, active, inactive, by role, new this week) |
| `/users/{id}` | PATCH | Admin update user details (name, email) |
| `/users/{id}/role` | PATCH | Change user role (with self-change prevention) |
| `/users/{id}/activate` | POST | Reactivate deactivated user |
| `/users/{id}/deactivate` | POST | Deactivate user (with self-deactivation prevention) |

**Key files created/modified:**

```
apps/backend/app/
├── schemas/user.py              # Added AdminUserUpdate, UserStats, UserListWithTotal
├── repositories/user.py         # Added search_users, get_stats, update_user_admin
└── modules/users/router.py      # Enhanced GET /users, added stats, admin update, activate

apps/frontend/
├── components/ui/
│   ├── select.tsx               # New: dropdown select component
│   ├── badge.tsx                # New: status/role badges
│   ├── dialog.tsx               # New: modal dialog component
│   └── index.ts                 # Updated: export new components
├── components/layouts/
│   └── dashboard-nav.tsx        # Updated: conditional admin nav item
├── hooks/
│   ├── use-admin.ts             # New: admin API hooks
│   └── index.ts                 # Updated: export admin hooks
└── app/(dashboard)/dashboard/admin/users/
    ├── page.tsx                 # New: admin users page
    └── components/
        ├── user-stats-cards.tsx # New: statistics display
        ├── user-filters.tsx     # New: search and filter bar
        ├── user-table.tsx       # New: user list with actions
        └── edit-user-dialog.tsx # New: edit user modal
```

**Features:**
- Statistics cards showing total, active, inactive users and weekly registrations
- Users by role breakdown (students, instructors, admins)
- Search by name or email with debounced input
- Filter by role (student, instructor, admin)
- Filter by status (active, inactive)
- Paginated user table with 10 users per page
- Inline role editing via dropdown
- Edit dialog for name/email updates
- Activate/deactivate toggle buttons
- Self-protection (cannot change own role or deactivate self)
- Admin-only access with automatic redirect for non-admins

---

### Phase 10: Upcoming

| Phase | Focus | Status |
|-------|-------|--------|
| 10 | Content Management | 🔲 |
| 11 | Gamification | 🔲 |
| 12 | Deployment & Production | 🔲 |

---

## Change Log

| Date | Stage | Summary |
|------|-------|---------|
| 2026-01-29 | 0 | Initial decisions approved. Defaults confirmed. Non-goals documented for future consideration. |
| 2026-01-29 | 1 | Next.js chosen over React SPA for native Auth.js support. CDN deferred to non-goals. Modular monolith chosen over microservices. |
| 2026-01-29 | 2 | Data model approved. 14 core tables defined. Token counting and execution logs included. Content versioning deferred. |
| 2026-01-29 | 3 | AI tutor design approved. 4-layer prompting, SSE streaming, Sonnet for tutoring. Explicit code sharing, no proactive hints in v1. |
| 2026-01-29 | 4 | Backend API design approved. RESTful with JWT auth, polling-based Judge0, sequential test execution, rate limits defined. |
| 2026-01-29 | 5 | Frontend architecture approved. Next.js App Router, TanStack Query + Zustand, lazy Monaco, dark mode only, keyboard shortcuts defined. |
| 2026-01-29 | 6 | Code execution approved. Self-hosted Judge0, 5s/256MB limits, ignore trailing whitespace comparison, no partial credit in v1. |
| 2026-01-29 | 7 | Deployment approved. Vercel + Railway, ~$30/mo initial, Sentry for errors, platform defaults for domains initially. |
| 2026-01-29 | - | **Planning complete.** All 8 stages approved. Ready for implementation. |
| 2026-01-30 | Phase 1 | Project foundation complete. Monorepo scaffolded, Docker Compose configured, backend/frontend structure in place. |
| 2026-01-30 | Phase 2 | Database & backend core complete. 16 SQLAlchemy models, Alembic setup, repository pattern, JWT auth middleware, user endpoints. |
| 2026-01-30 | Phase 3 | Frontend core complete. Auth.js v5 with Google OAuth + credentials, protected routes, dashboard layout, UI components, API hooks. |
| 2026-01-30 | Phase 4 | Course system complete. Full CRUD API for courses/modules/sections, enrollment, progress tracking, course listing and detail pages. |
| 2026-02-01 | Phase 5 | Quiz system complete. Quiz CRUD with 3 question types, grading (80% pass), attempt history, section progress tracking, quiz taking UI. |
| 2026-02-01 | Phase 6 | Code execution complete. Judge0 integration, Monaco Editor, code playground with 8 languages, execution history, Ctrl+Enter shortcut. |
| 2026-02-01 | Phase 7 | Project submissions complete. Project CRUD, test cases (hidden/visible), 5 comparison modes, submission grading, project workspace UI. |
| 2026-02-01 | Phase 8 | AI Tutor complete. Claude API with SSE streaming, conversation persistence, context-aware prompting, anti-cheating guardrails, rate limiting, full chat UI. |
| 2026-02-05 | Phase 9 | Admin features complete. User management page with stats, search/filter, CRUD operations, role management, activate/deactivate. New UI components (Select, Badge, Dialog). |
| 2026-02-11 | Phase 9 | Admin features verified working. Tested admin role assignment via SQL and confirmed admin UI accessible after re-login. |
