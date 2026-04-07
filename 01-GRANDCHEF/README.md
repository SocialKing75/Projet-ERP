# Chef d'Orchestre ERP v3.0.0

Orchestrateur léger pour workflows d'interventions terrain.

## 🚀 Quick Start

### Backend
```bash
source venv/bin/activate
python -m backend.main
# → http://localhost:8080
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

## 📋 Credentials (Phase 1)
- **Username**: `coucou`
- **Password**: `coucou`

## 📚 API Endpoints
- `GET /health` - Health check
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Current user
- `GET /api/workflows` - List workflows
- `POST /api/workflows` - Create workflow
- `GET /api/dashboard/stats` - Dashboard stats
- `GET /api/settings` - Settings

## 📦 Stack
- **Backend**: FastAPI + Uvicorn
- **Frontend**: React + TypeScript + Vite
- **Database**: SQLite (Phase 1)
- **Auth**: JWT tokens

## 🔧 Configuration
See `.env` for environment variables.

## 📄 License
Proprietary - Chef d'Orchestre Team
