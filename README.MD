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

## 12. System Flow Guide

Use this section as a reference for the presentation. Each part below can be one or two slides. The diagrams are written in Mermaid: GitHub draws them as pictures, so you can screenshot them for the slides.

### 12.1 System at a glance

DriveEase is a car rental system for a rental shop in Tagum City, Davao del Norte. It has three kinds of users:

| Role | What they do |
|---|---|
| **Customer** | Browses cars, books, pays online or at the desk, and keeps track of their bookings and payments. |
| **Staff** | Runs the front desk: walk-in bookings, vehicle handover, vehicle return and settlement. |
| **Admin** | Does everything staff can, plus fleet management, maintenance, the full payment ledger, rental history and reports. |

```mermaid
flowchart LR
    U[Customer / Staff / Admin] --> F[Desktop app<br/>Python + Flet]
    F -- HTTP + login token --> B[Backend API<br/>FastAPI]
    B --> D[(MySQL / MariaDB<br/>drive_ease)]
```

### 12.2 Sign in

```mermaid
flowchart LR
    L[Landing page] --> S{Has an account?}
    S -- No --> R[Register<br/>creates a Customer account]
    S -- Yes --> I[Sign in]
    R --> C
    I --> RO{Role}
    RO -- customer --> C[Customer dashboard]
    RO -- staff --> ST[Staff dashboard]
    RO -- admin --> AD[Admin dashboard]
```

New sign-ups are always customers. Staff and admin accounts are made by an admin.

### 12.3 Customer flow

Sidebar: **Overview · Create reservation · My reservations · Browse cars · Transactions · Settings**

```mermaid
flowchart TD
    A[Browse cars] --> B[Create reservation<br/>car, pick-up and return date/time, add-ons]
    B --> C[System checks the car is free<br/>and computes the total with 12% VAT]
    C --> D{Pay now?}
    D -- Pay online --> E[GCash or card<br/>confirm payment]
    D -- Pay later --> F[Pay at the desk on pick-up]
    E --> G[Booking CONFIRMED + receipt]
    F --> G
    G --> H[My reservations]
    H --> H1[Edit: until fully paid]
    H --> H2[Cancel: only before the start date]
    H --> H3[Pay now / view receipt]
    G --> T[Transactions page<br/>payments, deposits, refunds]
```

- The newest booking is always shown first.
- Every payment asks **"Confirm payment"** first, so nothing is charged by a wrong click.
- Online payment is a **demo**: no real money is charged.

### 12.4 Booking life cycle

```mermaid
stateDiagram-v2
    [*] --> Confirmed: booking made
    Confirmed --> Cancelled: cancelled before the start date
    Confirmed --> OnRent: staff hands over the car
    OnRent --> Completed: staff receives the return
    Cancelled --> [*]
    Completed --> [*]
```

| Status | Meaning |
|---|---|
| **Confirmed** | Booked. The car is held for those dates. |
| **On rent** | The customer has the car. |
| **Completed** | The car is back and the bill is settled. |
| **Cancelled** | Cancelled. It stays in the history; nothing is deleted. |

The payment status (**Unpaid → Partial → Paid**) is tracked separately from the booking status.

### 12.5 How the price is computed

```text
Rental   = days × (daily rate + add-ons per day)
Add-ons  = Child safety seat ₱250/day, Additional driver ₱350/day
Total    = Rental + 12% VAT
```

A car can be booked only if a unit is free on all the chosen dates. Confirmed and on-rent bookings both count against the car's number of units.

### 12.6 Staff flow (front desk)

Sidebar: **Overview · Reservations · Check-in & returns · Browse cars · Team & access · Settings**

```mermaid
flowchart TD
    W[Walk-in customer] --> WB[Walk-in booking]
    WB --> P
    O[Online booking] --> P[Pickups to hand over]
    P --> HO[Hand over<br/>driver's license, fuel out,<br/>₱5,000 security deposit, rental payment]
    HO --> R[Car is ON RENT]
    R --> RR[Receive return]
    RR --> S[Return & settlement]
    S --> DONE[COMPLETED<br/>car is available again]
```

**Return & settlement** works out the final bill:

| Charge | Rule |
|---|---|
| Outstanding rental balance | What is still unpaid on the booking |
| Late return | ₱500 per hour late |
| Fuel | Full ₱0 · 5/8 ₱300 · 4/8 ₱600 · 3/8 ₱900 · 2/8 ₱1,200 · 1/8 ₱1,500 · Empty ₱1,800 |
| Other additional fees | Typed in by staff (damage, cleaning, and so on) |

```mermaid
flowchart LR
    T[Total amount payable] --> D[Deduct from the ₱5,000 deposit first]
    D --> X{Deposit enough?}
    X -- Yes --> RF[Refund what is left<br/>of the deposit]
    X -- No --> AP[Customer pays the<br/>additional amount]
```

Staff picks the settlement method (Cash, GCash or Card), can keep the deposit instead of refunding it, and can write return inspection notes.

### 12.7 Admin flow

Sidebar: **Overview · Reservations · Fleet management · Browse cars · Transactions · Rental history · Team & access · Settings**

- **Overview**: total bookings, active rentals, cars available, and revenue collected after refunds.
- **Reservations**: every booking. Hand over and receive returns from here too.
- **Fleet management**: add or edit cars and photos, turn cars on or off for booking, and log maintenance. Opening a maintenance ticket makes the car unavailable.
- **Transactions**: the full payment ledger. Record a payment or a refund. A cancelled paid booking is refunded here.
- **Rental history**: past rentals, exportable to CSV.
- **Team & access**: manage user accounts.

### 12.8 Money rules

- Payment methods: **Cash, GCash, Credit/Debit card**.
- Each payment is one of: rental payment, security deposit, or refund.
- **Deposits held** = deposits collected − deposits refunded − deposits used for charges.
- **Revenue collected** counts rental payments minus rental refunds. Deposits are not revenue until they are used for charges.
- All amounts are whole pesos inside the system and saved with two decimals in the database.

### 12.9 Suggested slide order

1. Title: DriveEase, Car Rental Management System
2. Problem and goal
3. System at a glance: the three roles and the architecture (12.1)
4. Sign in and roles (12.2)
5. Customer booking flow (12.3)
6. Pricing and availability (12.5)
7. Booking life cycle (12.4)
8. Front desk: handover (12.6)
9. Return and settlement (12.6)
10. Admin tools (12.7)
11. Payments and money rules (12.8)
12. Live demo, then Q&A

Demo accounts (local test data only):

| Role | Email | Password |
|---|---|---|
| Admin | `admin@driveease.ph` | `Admin@DriveEase2026` |
| Staff | `staff@driveease.ph` | `Staff@DriveEase2026` |
| Customer | `customer@driveease.ph` | `Customer@2026` |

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
