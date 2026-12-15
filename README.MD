# DriveEase – Development Guide

Welcome to DriveEase!

This repository contains our Car Rental Management System.

## 1. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Programming language |
| Flet | Desktop frontend |
| FastAPI | Backend API |
| MySQL (Laragon) | Database |
| Git | Version control |
| GitHub | Team collaboration |

## 2. Team Responsibilities

- **Frontend Team:** Flet UI, screens, forms, navigation, and API integration.
- **Backend Developer:** FastAPI, database, models, schemas, services, and API endpoints.

Frontend developers should work inside `frontend/`. Backend development is maintained separately inside `backend/`.

## 3. Required Installations

Install the following:

1. [Python](https://www.python.org/downloads/)
2. [Git](https://git-scm.com/downloads)
3. [Visual Studio Code](https://code.visualstudio.com/)
4. [GitHub Account](https://github.com/)
5. [Laragon](https://laragon.org/download/) (with MySQL/MariaDB)

Recommended VS Code extensions:
- Python
- Pylance

Check your installations:

```powershell
python --version
git --version
```

## 4. Clone the Repository

1. Open our GitHub repository.
2. Click **Code → HTTPS → Copy URL**.
3. Open PowerShell or the VS Code terminal.
4. Run:

```powershell
git clone https://github.com/USERNAME/DriveEase.git
cd DriveEase/frontend
code .
```

Replace the example URL with our actual repository URL.

## 5. Setup Python Environment

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install frontend dependencies:

```powershell
pip install -r frontend/requirements.txt
```

If the requirements file does not exist yet, install the initial dependencies:

```powershell
pip install flet requests
```

## 6. Run the Frontend

```powershell
python frontend/main.py or python main.py (since naa naman mo inside sa frontend folder directory)
```

The actual entry point may change as the project develops.

## 7. Git Collaboration Workflow

**Important: Never work directly on `main`.**

### Step 1: Update your local repository

```powershell
git switch main
git pull origin main
```

### Step 2: Create your own branch

Example:

```powershell
git switch -c feature/frontend-login
```

Branch naming examples:

```text
feature/frontend-login
feature/frontend-dashboard
feature/frontend-cars
feature/frontend-rentals
fix/frontend-navigation
```

### Step 3: Write your code

Work on your assigned tasks.

### Step 4: Save your changes

```powershell
git add . or git add your_specific_file.py
git commit -m "feat: create login interface" (example commit)
```

### Step 5: Upload your branch

```powershell
git push -u origin feature/frontend-login
```

### Step 6: Create a Pull Request

1. Open our GitHub repository.
2. Go to **Pull Requests**.
3. Click **New Pull Request**.
4. Select `main` as the base branch.
5. Select your feature branch as the compare branch.
6. Describe your changes.
7. Click **Create Pull Request**.

Wait for code review and approval before merging.

## 8. Important Git Commands

| Command | Purpose |
|---|---|
| `git status` | Check modified files |
| `git branch` | List branches |
| `git switch main` | Switch to main |
| `git pull origin main` | Download latest main |
| `git add .` | Stage changes |
| `git commit -m "message"` | Save changes |
| `git push` | Upload changes |
| `git log --oneline` | View commit history |

## 9. Important Rules

1. Never push directly to `main`.
2. Always create your own feature branch.
3. Pull the latest changes before starting new tasks.
4. Do not modify another member's assigned files without coordination.
5. Test your code before creating a Pull Request.
6. Use meaningful commit messages.
7. Never upload passwords, API keys, `.env`, or `.venv`.

## 10. Git Ignore

Our repository should contain a `.gitignore` file:

```gitignore
.venv/
__pycache__/
*.pyc
.env
.idea/
.vscode/
dist/
build/
*.log
```

## 11. Backend Connection

The frontend communicates with FastAPI through HTTP requests.

Example backend URL:

```text
http://127.0.0.1:8001
```

FastAPI documentation:

```text
http://127.0.0.1:8001/docs
```

Use mock data while backend endpoints are still being developed.

Coordinate API endpoints and response formats with the backend developer.

---

**Remember:** Create your branch, write your code, commit, push, and submit a Pull Request.

Let's build DriveEase together!

**Project:** DriveEase – Car Rental Management System  
**Frontend:** Python + Flet  
**Flet Documentation:** https://flet.dev/docs/  
**Backend:** Python + FastAPI  
**Database:** MySQL (Laragon)  
**Collaboration:** Git + GitHub

**Repository:** https://github.com/Yronne19/Drive-Ease.git
