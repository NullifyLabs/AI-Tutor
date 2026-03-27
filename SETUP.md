# Setup Guide

This guide covers how to set up the AI Trainer application for local development.

## Prerequisites

- **Node.js** 20+ (for frontend)
- **Python** 3.11+ (for backend)
- **Docker** and **Docker Compose** (for infrastructure services)
- **Git** (for version control)

## Quick Start

### 1. Clone and Configure Environment

```bash
# Clone the repository
git clone <repository-url>
cd AI_Trainer

# Copy environment files
cp .env.example .env
cp apps/backend/.env.example apps/backend/.env
cp apps/frontend/.env.example apps/frontend/.env.local
```

### 2. Configure Environment Variables

Edit the `.env` files with your actual values:

**Root `.env`** (Docker services):
- Database credentials (defaults work for local dev)

**`apps/backend/.env`**:
- `DATABASE_URL` - PostgreSQL connection string
- `ANTHROPIC_API_KEY` - Your Anthropic API key
- `AUTH_SECRET` - Generate with `openssl rand -base64 32`

**`apps/frontend/.env.local`**:
- `AUTH_SECRET` - Generate with `openssl rand -base64 32`
- `AUTH_URL` - Set to `http://localhost:3000` for local dev
- `AUTH_GOOGLE_ID` / `AUTH_GOOGLE_SECRET` - Google OAuth credentials (optional, see below)
- `NEXT_PUBLIC_API_URL` - Backend API URL (`http://localhost:8000/api/v1`)

### Setting Up Google OAuth (Optional)

To enable "Sign in with Google":

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Navigate to **APIs & Services > Credentials**
4. Click **Create Credentials > OAuth client ID**
5. Select **Web application**
6. Add authorized redirect URIs:
   - `http://localhost:3000/api/auth/callback/google` (development)
7. Copy the Client ID and Client Secret to your `.env.local`

If you skip this step, the Google sign-in button will not work, but email/password authentication will still function once the backend auth endpoints are implemented.

### 3. Start Infrastructure Services

```bash
# Start PostgreSQL, Redis, and Judge0
docker compose up -d

# Verify services are running
docker compose ps
```

Services will be available at:
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- Judge0 API: `localhost:2358`

### 4. Set Up Backend

```bash
cd apps/backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# Install dependencies
pip install -e ".[dev]"

# Generate initial migration (first time only)
alembic revision --autogenerate -m "Initial migration"

# Run database migrations
alembic upgrade head

# Run the backend server
python -m uvicorn app.main:app --reload --port 8000

# Run the backend server on a public host
pm2 start "uvicorn app.main:app --host 0.0.0.0 --port 8000" --name backend 
```

Backend API will be available at `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 5. Set Up Frontend

```bash
cd apps/frontend

# Install dependencies
npm install

# Run the development server
npm run dev

# Run the backend server on a public host
pm2 start "npm run dev" --name frontend --cwd ~/AI_Tutor/apps/frontend
```

Frontend will be available at `http://localhost:3000`

### Frontend Routes

| Route | Description |
|-------|-------------|
| `/` | Landing page |
| `/login` | Sign in page |
| `/register` | Registration page |
| `/dashboard` | Main dashboard (protected) |
| `/dashboard/courses` | Course listing (protected) |
| `/dashboard/courses/[courseId]` | Course detail with modules (protected) |
| `/dashboard/courses/[courseId]/[sectionId]` | Section content viewer (protected) |
| `/dashboard/courses/[courseId]/[sectionId]/quiz` | Quiz taking interface (protected) |
| `/dashboard/courses/[courseId]/[moduleId]/project` | Module project workspace (protected) |
| `/dashboard/playground` | Code playground with Monaco Editor (protected) |
| `/dashboard/progress` | Progress tracking (protected) |
| `/dashboard/tutor` | AI tutor chat (protected) |
| `/dashboard/admin/users` | User management (admin only) |

Protected routes require authentication. Unauthenticated users are redirected to `/login`.

### Admin Routes

Admin routes are only accessible to users with the `admin` role. Non-admin users are redirected to `/dashboard`.

| Route | Description |
|-------|-------------|
| `/dashboard/admin/users` | View, search, and manage all users |

Admin features include:
- View user statistics (total, active, inactive, by role, new this week)
- Search users by name or email
- Filter users by role (student, instructor, admin) and status (active/inactive)
- Edit user details (name, email)
- Change user roles
- Activate/deactivate user accounts

## Available Scripts

### Backend (`apps/backend`)

| Command | Description |
|---------|-------------|
| `python -m uvicorn app.main:app --reload` | Start dev server with hot reload |
| `alembic upgrade head` | Run all pending migrations |
| `alembic revision --autogenerate -m "description"` | Create new migration |
| `alembic downgrade -1` | Rollback one migration |
| `alembic history` | Show migration history |
| `ruff check .` | Run linter |
| `ruff format .` | Format code |
| `pytest` | Run tests |
| `pytest --cov` | Run tests with coverage |

### Frontend (`apps/frontend`)

| Command | Description |
|---------|-------------|
| `npm run dev` | Start dev server |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |
| `npm run lint:fix` | Fix ESLint issues |
| `npm run format` | Format with Prettier |

### Docker

| Command | Description |
|---------|-------------|
| `docker compose up -d` | Start all services |
| `docker compose down` | Stop all services |
| `docker compose logs -f` | View logs |
| `docker compose ps` | Check service status |

## Infrastructure Services

### PostgreSQL (Main Database)

- **Port:** 5432
- **Database:** ai_trainer
- **User:** ai_trainer
- **Password:** ai_trainer_dev (local only)

Connect with:
```bash
psql postgresql://ai_trainer:ai_trainer_dev@localhost:5432/ai_trainer
```

### Redis

- **Port:** 6379
- Used for rate limiting and caching

### Judge0 (Code Execution)

- **API Port:** 2358
- Self-hosted sandbox for running student code
- Runs with a separate PostgreSQL instance

Test Judge0:
```bash
curl http://localhost:2358/about
```

## Troubleshooting

### npm install fails with permission errors

Clear the npm cache and try again:
```bash
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

### Docker services won't start

Check if ports are already in use:
```bash
lsof -i :5432  # PostgreSQL
lsof -i :6379  # Redis
lsof -i :2358  # Judge0
```

Stop conflicting services or change ports in `docker-compose.yml`.

### Judge0 not responding

Judge0 requires privileged mode for sandboxing. Ensure Docker has sufficient permissions:
```bash
docker compose down
docker compose up -d judge0 judge0_workers
docker compose logs judge0
```

### Backend can't connect to database

1. Verify PostgreSQL is running: `docker compose ps`
2. Check connection string in `apps/backend/.env`
3. Ensure the database exists: `docker compose exec postgres psql -U ai_trainer -c '\l'`

### "role ai_trainer does not exist" error

This usually means a local PostgreSQL is running on port 5432, intercepting connections meant for Docker.

Check what's using port 5432:
```bash
lsof -i :5432
```

If you see `postgres` (not `docker-proxy`), stop the local PostgreSQL:
```bash
# macOS with Homebrew
brew services stop postgresql

# Or quit Postgres.app if installed
```

Then retry your command.

## Database Migrations

The project uses Alembic for database migrations.

### Initial Setup (First Time Only)

Generate the initial migration after setting up the project:

```bash
cd apps/backend
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

Verify tables were created:
```bash
docker compose exec postgres psql -U ai_trainer -c '\dt'
```

### Creating a New Migration

After modifying models, generate a migration:

```bash
cd apps/backend
alembic revision --autogenerate -m "Add new field to users"
```

Review the generated migration in `alembic/versions/` before applying.

### Applying Migrations

```bash
alembic upgrade head
```

### Rolling Back

```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base
```

### Viewing History

```bash
alembic history --verbose
alembic current
```

## Testing

### Backend Tests

```bash
cd apps/backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_users.py

# Run with verbose output
pytest -v
```

**Note:** Tests require a separate test database (`ai_trainer_test`). Create it with:

```bash
docker compose exec postgres psql -U ai_trainer -c "CREATE DATABASE ai_trainer_test;"
```

## Making a User Admin

To access the admin user management page at `/dashboard/admin/users`, you need an admin account.

### Promote a User to Admin

```bash
# Replace 'your-email@example.com' with the actual email
docker compose exec postgres psql -U ai_trainer -d ai_trainer -c "UPDATE users SET role = 'admin' WHERE email = 'your-email@example.com';"
```

### Verify the Change

```bash
docker compose exec postgres psql -U ai_trainer -d ai_trainer -c "SELECT email, role FROM users WHERE role = 'admin';"
```

### Important

After updating the role in the database, you must **sign out and sign back in** for the change to take effect. The session token caches the user's role, so a fresh login is required to get the new admin role.

Once logged in as admin, you'll see a "Users" link in the sidebar navigation.

## Next Steps

Once local development is running:

1. Generate and run the initial database migration
2. Create a user account via the registration page
3. Test the code playground at `/dashboard/playground`
4. Create test courses, modules, sections, quizzes, and projects via the API
5. Test the full learning flow: enroll, complete sections, pass quizzes, submit projects

See `project.md` for the full implementation roadmap (currently on Phase 8: AI Tutor).
