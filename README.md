# AI Trainer

AI-powered programming education platform with interactive lessons, quizzes, hands-on projects, and a context-aware AI tutor.

## Project Structure

```
AI_Trainer/
├── apps/
│   ├── frontend/          # Next.js React application
│   │   ├── README.md      # Frontend documentation
│   │   ├── DESIGN_SYSTEM.md  # Visual design specifications
│   │   └── CHANGELOG.md   # Frontend changelog
│   └── backend/           # FastAPI Python application
│       └── README.md      # Backend documentation
└── CLAUDE.md              # AI assistant instructions
```

## Tech Stack

### Frontend
- Next.js 15 (App Router)
- React 18
- TypeScript
- Tailwind CSS 4
- Monaco Editor
- NextAuth.js

### Backend
- Python 3.11+
- FastAPI
- PostgreSQL
- SQLAlchemy
- Anthropic Claude API

### Code Execution
- Judge0 API (sandboxed execution)

## Features

- **Structured Learning**: Courses organized into levels, modules, and sections
- **Interactive Quizzes**: Multiple choice, multi-select, and code output questions
- **Hands-On Projects**: Coding challenges with automated test evaluation
- **AI Tutor**: Context-aware assistant that guides learning without giving direct answers
- **Progress Tracking**: Track completed courses, quizzes, and projects

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.11+
- PostgreSQL

### Frontend
```bash
cd apps/frontend
npm install
npm run dev
```

### Backend
```bash
cd apps/backend
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

## Documentation

- [Frontend README](./apps/frontend/README.md) - Development setup and project structure
- [Design System](./apps/frontend/DESIGN_SYSTEM.md) - Colors, typography, components
- [Frontend Changelog](./apps/frontend/CHANGELOG.md) - Version history
- [Backend README](./apps/backend/README.md) - API development

## License

Private - All rights reserved
