# Frontend Application (Next.js)

This directory contains the **Next.js** web interface for the project, built with TypeScript and Tailwind CSS.

---

## Directory Structure

```text
frontend/
├── app/                 # Application routes
├── src/                 # Application components and utilities
├── public/              # Static assets
├── next.config.mjs      # Next.js configuration
├── package.json         # Node dependencies and npm scripts
└── README.md            # Frontend setup and usage documentation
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
   Copy `.env.example` to `.env.local` and set the backend API URL:
   ```env
   NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
   ```

---

## Management Scripts

All scripts inside `frontend/scripts/` are designed to be executed directly from inside the `frontend/` directory:

| Script | Command | Description |
| :--- | :--- | :--- |
| **Setup** | `./scripts/setup.sh` | Installs Node dependencies (`npm install --legacy-peer-deps`). |
| **Build** | `./scripts/build.sh` | Builds the production version into `.next`. Does nothing when it is built already. |
| **Start** | `./scripts/start.sh` | Runs the built version (`npm run start`). Refuses to run when it is not built. |
| **Dev** | `./scripts/dev.sh` | Runs the development server, which updates when a file changes (`npm run dev`). |
| **Reset** | `./scripts/reset.sh` | Deletes `.next` and builds again. |

* **Local App URL:** `http://localhost:3000`
* **Demo only:** `Ctrl` + `.` opens a small menu to switch between the sample accounts of each role. To remove it, delete `src/components/demo-role-switcher.tsx` and its two lines in `src/components/shell.tsx`.
