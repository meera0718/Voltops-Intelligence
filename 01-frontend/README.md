# 01-frontend

Enterprise frontend application for **VoltOps Intelligence** — EV Fleet Dispatch, Depot Energy & Charging Optimization Platform.

## Stack

- React 18, TypeScript (strict), Vite 6
- Tailwind CSS + Radix / shadcn-style UI primitives (`Forest Luxury` palette)
- React Router v7, TanStack Query v5, Zustand v5
- React Hook Form + Zod, Axios, `date-fns`
- MapLibre GL JS, Apache ECharts, Lucide React
- Vitest + React Testing Library + ESLint + Prettier

## Commands

```bash
cd 01-frontend
npm install
npm run dev
npm run typecheck
npm run lint
npm run test
npm run build
```

## Integration Mode

By default (`VITE_DEMO_MODE` unset or `true`), the frontend runs against a synchronized **Demo / Simulated** data adapter so all three connected dashboards (`Live Fleet Operations`, `Depot Energy & Charging`, `Optimization & ROI`) and operational modules are interactive without a running FastAPI backend. Set `VITE_API_BASE_URL` and `VITE_DEMO_MODE=false` when connecting to `02-backend/`.
