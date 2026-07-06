import os
from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv

load_dotenv()

from app.database import init_db
from app.models import LogCreateRequest, FastingLogRequest
from app.ai_service import parse_food_entry
from app.crud import (
    create_food_log,
    delete_food_log,
    get_recent_logs,
    get_microbiome_stats,
    log_fasting
)

app = FastAPI(title="gutbud - Probiotic Vegetable Diary & Microbiome Auditor", version="1.0.0")

# Mount static files & templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/", response_class=HTMLResponse)
def read_root(request: Request):
    stats = get_microbiome_stats()
    recent_logs = get_recent_logs(limit=15)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "stats": stats,
            "recent_logs": recent_logs
        }
    )


@app.post("/api/log")
def create_log(payload: LogCreateRequest):
    if not payload.raw_text.strip():
        raise HTTPException(status_code=400, detail="Log entry cannot be empty.")
    
    # AI Parsing layer
    parse_result = parse_food_entry(payload.raw_text)
    
    # Save to database
    new_log = create_food_log(payload.raw_text, parse_result)
    stats = get_microbiome_stats()
    
    return JSONResponse({
        "success": True,
        "log": new_log,
        "stats": stats
    })

@app.get("/api/stats")
def get_stats():
    return JSONResponse(get_microbiome_stats())

@app.get("/api/logs")
def get_logs(limit: int = 20):
    return JSONResponse(get_recent_logs(limit=limit))

@app.delete("/api/log/{log_id}")
def remove_log(log_id: int):
    success = delete_food_log(log_id)
    if not success:
        raise HTTPException(status_code=404, detail="Log entry not found.")
    stats = get_microbiome_stats()
    return JSONResponse({"success": True, "stats": stats})

@app.post("/api/fasting")
def update_fasting(payload: FastingLogRequest):
    result = log_fasting(payload.date, payload.fasting_hours)
    stats = get_microbiome_stats()
    return JSONResponse({"success": True, "fasting": result, "stats": stats})
