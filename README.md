# RankSleuth 🔍

> **Finding the Cause of Drops in Google and AI Search Visibility**

RankSleuth is a web application that tracks a site's Google rank and its mentions in AI answers on a schedule. It records changes to a site's pages and its competitors' pages. When visibility drops, it tests the possible causes against the collected data and reports the most likely one with a confidence level.

---

## 🏗️ Project Status

| Phase | Description | Status |
|-------|-------------|--------|
| **Phase 1** | Auth system — Login, Register, Forgot/Reset Password | ✅ Complete |
| **Phase 2** | Site management + Google Search Console integration | 🔜 Next |
| **Phase 3** | Rank tracking + AI mention monitoring | 🔜 Planned |
| **Phase 4** | Drop detection + cause diagnosis engine | 🔜 Planned |
| **Phase 5** | Dashboard UI + alerts + reports | 🔜 Planned |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | FastAPI (Python 3.11+) |
| **Auth** | JWT (python-jose) + bcrypt (passlib) |
| **Database** | SQLite (dev) / PostgreSQL (prod) via SQLAlchemy |
| **Frontend** | React 18 + React Router v6 |
| **HTTP Client** | Axios |

---

## 🚀 Quick Start

### Backend

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment variables
cp .env.example .env
# Edit .env and set a strong SECRET_KEY

# 4. Run the server
uvicorn main:app --reload --port 8000
```

API docs at: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm start
```

App at: http://localhost:3000

---

## 🔐 Auth API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/register` | Create a new account |
| `POST` | `/auth/login` | Sign in, receive JWT token |
| `GET`  | `/auth/me` | Get current user (requires Bearer token) |
| `POST` | `/auth/forgot-password` | Request a password-reset token |
| `POST` | `/auth/reset-password` | Set a new password using the reset token |

---

## 👥 Team

| Name | Roll No | Role |
|------|---------|------|
| Sarthak Jain | E23CSEU1494 | Team Lead |
| Kovid Chhabra | E23CSEU1491 | Developer |
| Kumar Shubham | E23CSEU1510 | Developer |

**Institution:** Bennett University | **Course:** CSET400C Capstone Project

---

## 📄 License

Academic project — not for commercial use.
