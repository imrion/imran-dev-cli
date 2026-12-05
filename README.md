# imran-dev — personal Django + React project generator

This tool creates a new project by copying your existing working Django + React project, then recreates dependencies and a fresh SQLite database.

## One-time setup (Windows)

1. Extract this folder somewhere permanent, for example:

   `C:\Users\MD Imran\imran-dev-cli`

2. Open PowerShell in that extracted folder and run:

   ```powershell
   uv tool install --editable .
   ```

3. The command `imran-dev` is now available in new terminals.

## Create a project

Open PowerShell in the parent folder where you want the new project, then run:

```powershell
imran-dev student-management
```

Or provide a full destination path:

```powershell
imran-dev "D:\MyProjects\student-management"
```

Then open it in VS Code:

```powershell
cd student-management
code .
```

For an absolute path, `cd` to that path before `code .`.

## Important: template path

The default template path is set in `src/imran_dev/cli.py` to:

`C:\Users\MD Imran\OneDrive\Desktop\Django + React Project\basic project setup`

If your working starter project is moved, edit `DEFAULT_TEMPLATE` in `cli.py`, then run this again from this folder:

```powershell
uv tool install --editable .
```

You can also override the template path for one run:

```powershell
imran-dev new-project --template "D:\path\to\your\starter-project"
```

## What it copies / regenerates

- Copies your backend and frontend source/configuration.
- Does not copy `.venv`, `node_modules`, `.git`, Python caches, or SQLite database files.
- Runs `uv sync` in `backend`.
- Runs Django migrations to create a fresh SQLite database.
- Runs `npm ci` (or `npm install` if no package lock exists) in `frontend`.

Requires `uv`, Python, Node.js, and npm to be installed and available in PATH.
