# Frontend Application (Next.js)

The **Next.js** web interface of the project, written in TypeScript with Tailwind CSS. It talks to the backend API (see [`../backend/README.md`](../backend/README.md)); the pages and their calls are listed in [`PAGES.md`](PAGES.md). Arabic and English, switchable at any time (Arabic is right to left).

---

## Directory Structure

```text
frontend/
├── app/                 # routes, one folder per page (visitor, guide, desk, analytics, admin, profile, sign-in)
├── src/
│   ├── components/      # shared components (providers, shell and menus, forms, lists, charts)
│   ├── util/            # api client, hooks, formatting, roles, storage
│   └── types.ts         # shared types
├── tsconfig.json        # TypeScript configuration (keep the `@/` alias to `src/`)
├── next.config.mjs      # Next.js configuration
├── package.json         # dependencies and npm scripts
└── PAGES.md             # every page, and the API calls behind it
```

---

## Prerequisites

* **Node.js** (LTS recommended) and **npm**
* **Git Bash** or a POSIX-compatible shell (to run `.sh` scripts on Windows)

---

## Initial Setup

1. **Navigate to the frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   Run the setup script (uses `--legacy-peer-deps` to avoid peer dependency stalls):
   ```bash
   ./scripts/setup.sh
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env.local` and set the backend API URL (the default is `http://127.0.0.1:8000`):
   ```env
   NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
   ```

---

## Management Scripts

All scripts inside `frontend/scripts/` are designed to be executed directly from inside the `frontend/` directory:

| Script | Command | Description |
| :--- | :--- | :--- |
| **Setup** | `./scripts/setup.sh` | Installs Node dependencies (`npm install --legacy-peer-deps`). |
| **Build** | `./scripts/build.sh` | Type-checks the TypeScript and compiles it into JavaScript (`.next`). |
| **Start** | `./scripts/start.sh` | Runs the compiled JavaScript (`npm run start`). |
| **Dev** | `./scripts/dev.sh` | Runs the TypeScript source in development mode; it updates when a file changes (`npm run dev`). |
| **Reset** | `./scripts/reset.sh` | Deletes `.next` and compiles again. |

* **Checks:** `npm run typecheck` (TypeScript) and `npm run lint` (ESLint); `build.sh` also type-checks.
* **Local App URL:** `http://localhost:3000`
* **Demo only:** `Ctrl` + `.` opens a small menu to switch between the sample accounts of each role. To remove it, delete `src/components/demo-role-switcher.tsx` and its two lines in `src/components/shell.tsx`.
