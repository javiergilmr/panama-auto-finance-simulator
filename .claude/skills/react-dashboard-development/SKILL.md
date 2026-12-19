---
name: react-dashboard-development
description: Conventions for pages, components and charts in the React frontend.
---

# Frontend conventions

- Shared inputs (vehicle, down payment, rate, term, budget) live in `useSettings`. Filters live in the URL through `useFilters`.
- Server data goes through TanStack Query and `services/api.ts`. Debounce values typed by the user with `useDebounced`.
- Use the pieces in `components/ui.tsx` before writing new ones.
- Colors are the tokens in `index.css`. Green and red mean within or over budget and nothing else. Never rely on color alone.
- Charts go in `ChartCard`, which adds the same data as a table. One axis per chart. The three series colors are checked for color-vision deficiency; do not reorder them.

Check with `npm run typecheck`, `npm test`, then look at the page at 375 px and 1440 px in both themes.
