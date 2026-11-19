# RankSleuth 🔍

> **Finding the Cause of Drops in Google and AI Search Visibility**

RankSleuth is a web application that tracks a site's Google rank and its mentions in AI answers on a schedule. It records changes to a site's pages and its competitors' pages. When visibility drops, it tests the possible causes against the collected data and reports the most likely one with a confidence level.

---

## 🏗️ Project Status

| Phase | Description | Status |
|-------|-------------|--------|
| **Phase 1** | Auth system — Login, Register, Forgot/Reset Password | ✅ Complete |
| **Phase 2** | Site & Keyword Management, Rank Snapshots & Dashboard | ✅ Complete |
| **Phase 3** | Automated Rank tracking scheduler + AI mention monitoring | 🔜 Next |
| **Phase 4** | Drop detection + cause diagnosis engine (CUSUM, STL, CausalImpact) | 🔜 Planned |
| **Phase 5** | Alerts & Notifications + PDF report generation | 🔜 Planned |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | FastAPI (Python 3.9+) |
| **Auth** | JWT (python-jose) + bcrypt |
| **Database** | SQLite (dev) / PostgreSQL (prod) via SQLAlchemy 2.0 |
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

# 4. Run the server
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm start
```

App: http://localhost:3000

---

## 🔐 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/register` | Create a new account |
| `POST` | `/auth/login` | Sign in, receive JWT Bearer token |
| `GET`  | `/auth/me` | Current user profile |
| `POST` | `/auth/forgot-password` | Request password-reset token |
| `POST` | `/auth/reset-password` | Set new password with token |

### Tracked Sites (Phase 2)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/sites` | List user's active tracked sites |
| `POST` | `/sites` | Add a new website domain to track |
| `GET`  | `/sites/{id}` | Get site details |
| `PUT`  | `/sites/{id}` | Update site label or settings |
| `DELETE` | `/sites/{id}` | Remove a tracked site |

### Keywords & Snapshots (Phase 2)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/sites/{site_id}/keywords` | List all tracked keywords for a site |
| `POST` | `/sites/{site_id}/keywords` | Add a keyword to monitor |
| `DELETE` | `/sites/{site_id}/keywords/{id}` | Delete a tracked keyword |
| `POST` | `/sites/{site_id}/keywords/{id}/snapshots` | Record rank snapshot (position, impressions, clicks) |
| `GET`  | `/sites/{site_id}/keywords/{id}/history` | Get ranking history over time |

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
