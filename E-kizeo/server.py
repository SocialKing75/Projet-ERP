from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from services.kizeo_service import kizeo_service
from main import run
import uvicorn
import structlog
from pydantic import BaseModel

logger = structlog.get_logger(__name__)

app = FastAPI(title="Kizeo export to Dropbox")

@app.on_event("startup")
async def startup_event():
    from config import settings
    logger.info("startup_config_check",
                kizeo_url=settings.KIZEO_API_URL)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ExportRequest(BaseModel):
    form_id: str
    data_id: str | None = None
    export_id: str | None = None

class WebhookPayload(BaseModel):
    form_id: str
    data_id: str
    # Kizeo might send more, but we only need these

@app.post("/webhook")
async def kizeo_webhook(payload: WebhookPayload, background_tasks: BackgroundTasks):
    try:
        logger.info("webhook_received", form_id=payload.form_id, data_id=payload.data_id)
        # Import run here to avoid circular imports if any, 
        # but main.py imports services so it should be fine.
        from main import process_single_entry
        background_tasks.add_task(process_single_entry, payload.form_id, payload.data_id)
        return {"status": "accepted"}
    except Exception as e:
        logger.exception("webhook_error")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users")
async def list_users():
    try:
        users = kizeo_service.get_users()
        return users
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/forms/{form_id}")
async def get_form(form_id: str):
    try:
        return kizeo_service.get_form_details(form_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/forms/{form_id}/data")
async def list_form_data(form_id: str, offset: int = 0, limit: int = 20):
    try:
        return kizeo_service.get_data_page(form_id, offset, limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/forms")
async def list_forms():
    try:
        forms = kizeo_service.get_forms()
        # Clean response for the main list
        return [{"id": f.get("id"), "name": f.get("name"), "status": f.get("status")} for f in forms]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/forms/{form_id}/exports")
async def list_form_exports(form_id: str):
    try:
        return kizeo_service.get_exports(form_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/export")
async def trigger_export(request: ExportRequest, background_tasks: BackgroundTasks):
    try:
        from main import run, process_single_entry
        if request.data_id:
            # Export a specific entry
            background_tasks.add_task(process_single_entry, request.form_id, request.data_id, export_id=request.export_id)
            return {"status": "success", "message": f"Export lancé pour la donnée {request.data_id}"}
        else:
            # For manual export from the UI
            background_tasks.add_task(run, form_ids=[request.form_id], only_unread=False, export_id=request.export_id)
            return {"status": "success", "message": f"Export lancé pour le formulaire {request.form_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    try:
        forms = kizeo_service.get_forms()
        users = kizeo_service.get_users()
        return {
            "forms_count": len(forms),
            "users_count": len(users),
            "active_forms": len([f for f in forms if f.get("status") in ("active", None)])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
