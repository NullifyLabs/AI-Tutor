# Changelog

All notable changes to the AI Trainer frontend will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

### Changed

#### Light Theme Visual Redesign (2026-02-04)

Complete transformation from dark theme to a modern, polished light theme.

**Foundation:**
- Updated `globals.css` with new light theme CSS variables
- Extended `tailwind.config.ts` with custom shadows, gradients, and semantic colors
- Added Google Fonts (Inter + JetBrains Mono) via `next/font/google` in `layout.tsx`
- Removed `dark` class from HTML element

**Color Palette:**
- Main background: `#FAFBFC` (soft off-white)
- Cards: `#FFFFFF` (white)
- Primary: `#2563EB` (blue) with hover state `#1D4ED8`
- Added semantic colors for success (`#059669`), warning (`#D97706`), error (`#DC2626`)
- Added light variants for badges and backgrounds

**Typography:**
- Body/Headings: Inter (Google Fonts)
- Code: JetBrains Mono (Google Fonts)

**UI Components:**
- `button.tsx`: Updated all variants with light colors, added hover lift animation and shadow effects
- `input.tsx`: White backgrounds with light borders, proper focus ring
- `card.tsx`: White backgrounds with subtle shadows, hover lift effect

**Layout:**
- `dashboard-nav.tsx`: White sidebar with light blue active states

**Code Components:**
- `code-editor.tsx`: Changed Monaco theme from `"vs-dark"` to `"vs"` (light)
- `output-panel.tsx`: Light backgrounds with semantic status colors

**Pages Updated:**
- Landing page (`page.tsx`): Hero gradient background, feature cards with hover effects
- Dashboard (`dashboard/page.tsx`): Light theme cards and typography
- AI Tutor (`tutor/page.tsx`): Chat bubbles (user: blue, AI: white with border)
- Login/Register: Auth cards with light styling
- Quiz page: Light theme with pass/fail semantic colors
- Project page: Light backgrounds with test result styling

**Visual Enhancements:**
- Added subtle shadows (`--shadow-sm`, `--shadow-md`, `--shadow-lg`, `--shadow-primary`)
- Added gradients (hero gradient, accent text gradient)
- Added micro-animations (200ms transitions, hover lifts)
- Added custom scrollbar styling

### Fixed

- Added Suspense boundary to login page for `useSearchParams()` compatibility
- Fixed ESLint errors for unused imports and reserved `module` variable name

---

## [0.1.0] - Initial Release

- Initial frontend implementation with dark theme
- Authentication (login/register) pages
- Dashboard with course cards
- AI Tutor chat interface with streaming
- Quiz system with multiple choice and code output questions
- Project submission with test results
- Code playground with Monaco Editor
- Progress tracking page
