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
├── assets/             # Images, icons, and styles
│
├── components/         # Reusable UI components
│
├── pages/              # Application pages
│   ├── dashboard/
│   ├── cars/
│   ├── bookings/
│   ├── customers/
│   └── payments/
│
├── services/           # Backend API communication
│
├── models/             # Frontend data models
│
├── utils/              # Helper functions
│
├── main.py             # Application entry point
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
```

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
