# 🚗 DriveEase – Frontend

**DriveEase** is a Car Rental Management System developed using Python and the Flet framework. It provides the user interface for managing vehicle rentals, bookings, customers, and payments.

## 🛠️ Technologies Used

- **Python** – Main programming language
- **Flet** – Frontend UI framework
- **HTTPX** – HTTP requests to the backend API
- **FastAPI** – Backend API (separate project)
- **MySQL** – Database (managed by the backend)

## 📋 Prerequisites

Before cloning the project, make sure you have installed:

- [Python](https://www.python.org/downloads/)
- [Git](https://git-scm.com/downloads/)
- [Visual Studio Code](https://code.visualstudio.com/) (Recommended)

## 📥 Installation and Setup

### 1. Clone the Repository

Open your terminal and execute:

```bash
git clone YOUR_REPOSITORY_URL
```

Navigate to the project folder:

```bash
cd DriveEase/frontend
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment.

**Windows (CMD):**
```bash
venv\Scripts\activate
```

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

Make sure your virtual environment is activated.

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file if required by the project.

Example:

```env
API_BASE_URL=http://127.0.0.1:8000
```

Ask the backend developer for the correct API URL.

### 5. Run the Application

```bash
flet run main.py
```

The application should now launch on your computer.

## 📁 Project Structure

```text
frontend/
│
├── assets/                    # Images, fonts, and styles
│   ├── fonts/                 # Inter font that the app loads (with its licence)
│   ├── images/hero.jpg        # Extra car artwork (not used in the current layout)
│   └── styles.py              # Colour palettes and the light/dark theme
│
├── components/                # Reusable UI components
│   ├── base.py                # Component base class
│   ├── hover_button.py        # Button with a hover colour
│   ├── inputs.py              # Styled text field, dropdown, checkbox, slider
│   ├── nav_item.py            # One sidebar link
│   ├── sidebar.py             # Sidebar with the dark mode switch
│   ├── page_header.py         # Page title row
│   ├── reservation_form.py    # Reservation form
│   └── summary_card.py        # Live booking summary
│
├── pages/                     # Application pages
│   ├── landing_page.py        # Landing screen: nav, hero, toolkit, steps, FAQ
│   ├── login_page.py          # Backend-connected login screen
│   ├── register_page.py       # Backend-connected registration screen
│   ├── user_dashboard_page.py # Client dashboard: overview and reservations
│   └── reservation_page.py    # Reusable reservation content and standalone page
│
├── services/                  # Backend API communication
│   └── api_client.py          # Login and registration requests
│
├── utils/                     # Helper functions
│   ├── models.py              # Vehicle, add-on and reservation data models
│   ├── pricing.py             # Price calculation
│   └── formatters.py          # Money and day text helpers
│
├── app.py              # DriveEaseApp class
├── main.py             # Application entry point
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
```

The app opens on the landing page. Login and registration now call the FastAPI
backend at `API_BASE_URL` (default: `http://127.0.0.1:8000`). After successful
authentication, the app enters
`UserDashboard`, which owns the client navigation and exposes the
`overview()` personal summary, the client's reservations list, and the
create-reservation flow. The reservation form and summary still live in
`components/`, so the reservation screen can also be mounted standalone when
needed. Registration logs the new customer in immediately using the token
returned by `/auth/register`.

Each screen is a class. Each reusable widget is a class in `components/`.

The text uses the Inter font, which is stored in `assets/fonts/`. The app
registers it in `assets/styles.py`, so it does not need to be installed on the
computer.
The theme is one object (`AppTheme`). The switch in the sidebar changes the theme
and redraws the screen with the new colours.

## 👥 Development Guidelines

To keep the project organized, please follow these guidelines:

1. Always pull the latest changes before starting your work.
2. Create a separate branch for your assigned task.
3. Use reusable components whenever possible.
4. Keep API requests inside the `services/` directory.
5. Do not commit your virtual environment (`venv/`).
6. Write clean and understandable code.

### Git Workflow

Before starting your work:

```bash
git pull origin main
```

Create your own branch:

```bash
git checkout -b feature/your-feature-name
```

After making changes:

```bash
git add .
git commit -m "Add: your feature description"
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## ⚠️ Important Notes

- Never commit your `.env` file or sensitive credentials.
- Make sure your virtual environment is activated before installing packages or running the application.
- The FastAPI backend must be running for frontend features that require API communication.
- Do not modify another developer's assigned files without coordination.

---

**DriveEase – Drive Smart. Rent Easy.**
