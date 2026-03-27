# AI Trainer Frontend

Frontend application for the AI-powered programming education platform.

## Tech Stack

- Next.js 15 (App Router)
- React 18
- TypeScript
- Tailwind CSS 4
- Monaco Editor (code editing)
- NextAuth.js (authentication)
- TanStack Query (data fetching)

## Development

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

## Project Structure

```
apps/frontend/
├── app/                    # Next.js App Router pages
│   ├── (auth)/            # Authentication pages (login, register)
│   ├── (dashboard)/       # Protected dashboard pages
│   ├── globals.css        # Global styles and CSS variables
│   ├── layout.tsx         # Root layout with providers
│   └── page.tsx           # Landing page
├── components/
│   ├── ui/                # Reusable UI components
│   ├── code/              # Code editor components
│   ├── layouts/           # Layout components
│   └── providers.tsx      # Context providers
├── lib/                   # Utilities and helpers
└── tailwind.config.ts     # Tailwind configuration
```

## Design System

See [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md) for the complete design system documentation including:
- Color palette
- Typography
- Component specifications
- Animation guidelines

## Environment Variables

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-key
```
