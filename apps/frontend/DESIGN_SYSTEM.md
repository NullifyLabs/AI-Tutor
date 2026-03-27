# AI Trainer Design System

This document outlines the visual design system for the AI Trainer frontend application.

**Last Updated:** February 2026
**Theme:** Light

---

## Color Palette

### Backgrounds

| Purpose | CSS Variable | Hex Value | Usage |
|---------|--------------|-----------|-------|
| Main background | `--background` | `#FAFBFC` | Page backgrounds |
| Card background | `--card` | `#FFFFFF` | Cards, modals |
| Code background | `--code-bg` | `#F6F8FA` | Code blocks, editor loading |

### Text

| Purpose | CSS Variable | Hex Value | Usage |
|---------|--------------|-----------|-------|
| Primary text | `--foreground` | `#1A202C` | Headings, body text |
| Secondary text | `--muted-foreground` | `#718096` | Descriptions, hints |

### Primary (Blue)

| Purpose | CSS Variable | Hex Value | Usage |
|---------|--------------|-----------|-------|
| Default | `--primary` | `#2563EB` | Buttons, links, accents |
| Hover | `--primary-hover` | `#1D4ED8` | Button hover states |
| Light | `--primary-light` | `#DBEAFE` | Badges, selected states |
| Foreground | `--primary-foreground` | `#FFFFFF` | Text on primary bg |

### Secondary

| Purpose | CSS Variable | Hex Value | Usage |
|---------|--------------|-----------|-------|
| Default | `--secondary` | `#F1F5F9` | Secondary buttons, surfaces |
| Foreground | `--secondary-foreground` | `#1A202C` | Text on secondary bg |

### Semantic Colors

| Status | Default | Light Variant | Usage |
|--------|---------|---------------|-------|
| Success | `#059669` | `#D1FAE5` | Pass states, success messages |
| Warning | `#D97706` | `#FEF3C7` | Pending states, warnings |
| Error | `#DC2626` | `#FEE2E2` | Fail states, error messages |

### Borders

| Purpose | CSS Variable | Hex Value |
|---------|--------------|-----------|
| Default border | `--border` | `#E2E8F0` |
| Input border | `--input` | `#CBD5E1` |
| Focus ring | `--ring` | `#2563EB` |

---

## Typography

### Font Families

| Type | Font | CSS Variable | Usage |
|------|------|--------------|-------|
| Sans-serif | Inter | `--font-sans` | Headings, body text, UI |
| Monospace | JetBrains Mono | `--font-mono` | Code, technical content |

Fonts are loaded via `next/font/google` for optimal performance.

### Font Sizes

Uses Tailwind's default type scale:
- `text-xs`: 12px
- `text-sm`: 14px
- `text-base`: 16px
- `text-lg`: 18px
- `text-xl`: 20px
- `text-2xl`: 24px
- `text-3xl`: 30px
- `text-5xl`: 48px
- `text-6xl`: 60px

---

## Shadows

| Name | CSS Variable | Value | Usage |
|------|--------------|-------|-------|
| Small | `--shadow-sm` | `0 1px 3px rgba(0,0,0,0.05)` | Cards, inputs |
| Medium | `--shadow-md` | `0 4px 6px rgba(0,0,0,0.05)` | Hover states |
| Large | `--shadow-lg` | `0 10px 15px rgba(0,0,0,0.05)` | Modals, dropdowns |
| Primary | `--shadow-primary` | `0 4px 14px rgba(37,99,235,0.25)` | Primary button hover |

---

## Gradients

### Hero Gradient
```css
background: linear-gradient(135deg, #FAFBFC, #EBF4FF, #F0F9FF);
```
Used for the landing page hero section.

### Accent Text Gradient
```css
background: linear-gradient(135deg, #2563EB, #8B5CF6);
-webkit-background-clip: text;
color: transparent;
```
Used for accent text like "AI-Powered" on the landing page.

---

## Animations

### Transitions

Default transition for all interactive elements:
```css
transition: all 200ms ease;
```

### Hover Effects

**Button Lift:**
```css
transform: translateY(-1px);
box-shadow: var(--shadow-primary); /* for primary buttons */
```

**Card Lift:**
```css
transform: translateY(-2px);
box-shadow: var(--shadow-md);
```

### Loading States

Spinner animation:
```css
animation: spin 1s linear infinite;
border: 4px solid var(--primary);
border-top-color: transparent;
```

---

## Components

### Button

**Variants:**

| Variant | Background | Text | Border | Hover |
|---------|------------|------|--------|-------|
| Primary | `--primary` | `--primary-foreground` | none | Lift + shadow |
| Secondary | `--secondary` | `--secondary-foreground` | `--border` | Lift |
| Outline | `white` | `--foreground` | `--border` | bg: secondary |
| Ghost | transparent | `--foreground` | none | bg: secondary |
| Destructive | `--destructive` | `--destructive-foreground` | none | Lift |

**Sizes:**

| Size | Height | Padding | Font |
|------|--------|---------|------|
| Small | 32px | 12px | 14px |
| Medium | 40px | 16px | 16px |
| Large | 48px | 24px | 18px |

### Card

- Background: `--card` (white)
- Border: 1px solid `--border`
- Border radius: 8px (rounded-lg)
- Shadow: `--shadow-sm`
- Hover: `--shadow-md` + translateY(-2px)

### Input

- Background: white
- Border: 1px solid `--input`
- Border radius: 6px (rounded-md)
- Focus: ring-2 `--ring`, border `--primary`
- Error: border `--destructive`

### Chat Messages

**User messages:**
- Background: `--primary`
- Text: `--primary-foreground`
- Alignment: right

**AI messages:**
- Background: white
- Border: 1px solid `--border`
- Text: `--foreground`
- Alignment: left

### Quiz Options

**Unselected:**
- Background: white
- Border: `--border`

**Selected:**
- Background: `--primary-light`
- Border: `--primary`

**Correct (results):**
- Background: `--success-light`
- Border: `--success`

**Incorrect (results):**
- Background: `--error-light`
- Border: `--error`

### Dashboard Navigation

- Sidebar background: white
- Border: right 1px solid `--border`
- Active item: bg `--primary-light`, text `--primary`
- Inactive item: text `--muted-foreground`
- Hover: bg `--secondary`

---

## Monaco Editor

- Theme: `"vs"` (Visual Studio Light)
- Font: JetBrains Mono, 14px
- Disabled: minimap, scroll beyond last line
- Enabled: bracket pair colorization, folding, smooth scrolling

---

## Files Modified

The following files implement this design system:

### Foundation
- `app/globals.css` - CSS variables
- `tailwind.config.ts` - Tailwind theme extensions
- `app/layout.tsx` - Google Fonts setup

### Components
- `components/ui/button.tsx`
- `components/ui/input.tsx`
- `components/ui/card.tsx`
- `components/layouts/dashboard-nav.tsx`
- `components/code/code-editor.tsx`
- `components/code/output-panel.tsx`

### Pages
- `app/page.tsx` - Landing page
- `app/(auth)/login/page.tsx`
- `app/(auth)/register/page.tsx`
- `app/(dashboard)/dashboard/page.tsx`
- `app/(dashboard)/dashboard/tutor/page.tsx`
- `app/(dashboard)/dashboard/courses/[courseId]/sections/[sectionId]/quiz/page.tsx`
- `app/(dashboard)/dashboard/courses/[courseId]/modules/[moduleId]/project/page.tsx`

---

## Accessibility

- All text colors meet WCAG AA contrast ratio (4.5:1)
- Focus states use visible ring outlines
- Interactive elements have clear hover/active states
- Loading states include spinner animations
