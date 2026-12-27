"""Local Violet v3 demo. Start with python -m uvicorn app.violet_v3:app."""
import asyncio
import csv
import json
import os
import sqlite3
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from app.grok_review import interpret_musakhan, review_note, simplify_items
from app.speech import small_available, transcribe
from app.feedback import personalize, profile, records, review_learning_notes, save_learning_note, save_clarification
from src.unified_review import classify_csv, read_csv
from src.violet_v3_models import analyze, metadata, purchase_csv_decisions


WEB = Path(__file__).resolve().parent / "violet_v3_web"
CSV_MAX_BYTES = 5 * 1024 * 1024
# Several estimators use CPU threads internally. Queue concurrent jobs before the thread pool.
inference_slot = asyncio.Semaphore(1)
speech_slot = asyncio.Semaphore(1)


async def dictate(request):
    language = request.query_params.get("language")
    if language not in {"en", "ar", "mixed"}:
        return error("Choose English, Arabic or mixed speech for dictation.", 400)
    audio = await limited_body(request, 4 * 1024 * 1024)
    if audio is None:
        return error("The recording is too large. Try a shorter expense.", 413)
    try:
        async with speech_slot:
            text = await run_in_threadpool(transcribe, audio, language)
    except ValueError as exc:
        return error(str(exc), 422)
    except (ImportError, RuntimeError, OSError):
        return error("The local speech engine is unavailable.", 503)
    return JSONResponse({"text": text})


def error(message, status):
    return JSONResponse({"error": message}, status_code=status)


async def limited_body(request, limit):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            return None
        body.extend(chunk)
    return bytes(body)


async def home(request):
    page = (WEB / "index.html").read_text(encoding="utf-8")
    multilingual = small_available()
    languages = "en ar mixed" if multilingual else ("en" if os.name == "nt" else "")
    page = page.replace('data-local-languages=""', f'data-local-languages="{languages}"')
    if multilingual:
        page = page.replace('<!-- mixed-dictation -->', '<option value="mixed">EN + عربي</option>')
    if getattr(request.app.state, "purchase_only", False):
        page = page.replace("data-standby-control", "hidden").replace("data-standby-input", "disabled")
    return HTMLResponse(page)


async def model_list(request):
    try:
        return JSONResponse(await run_in_threadpool(metadata))
    except FileNotFoundError:
        return error("The model catalog or review policy is missing from this checkout.", 503)


async def feedback(request):
    owner = profile(request)
    if not owner:
        return error("A browser profile is required.", 401)
    body = {}
    if request.method in ("POST", "DELETE"):
        raw = await limited_body(request, 65536 if request.url.path == "/api/clarification-labels" else 8192)
        if raw is None:
            return error("Feedback is too large.", 413)
        try:
            body = json.loads(raw)
        except (ValueError, RecursionError):
            return error("Invalid feedback.", 400)
        if not isinstance(body, dict):
            return error("Invalid feedback.", 400)
    try:
        if request.url.path == "/api/clarification-labels":
            return JSONResponse(await run_in_threadpool(save_clarification, owner, body))
        if request.url.path == "/api/learning-comparison":
            from app.learning_comparison import compare_approved
            async with inference_slot:
                result = await run_in_threadpool(compare_approved, owner)
            return JSONResponse(result, headers={"Cache-Control": "no-store"})
        if request.url.path == "/api/learning-review":
            result = await run_in_threadpool(review_learning_notes, owner,
                                             body if request.method == "POST" else None)
            return JSONResponse(result, headers={"Cache-Control": "no-store"})
        if request.url.path == "/api/learning-notes":
            saved = await run_in_threadpool(save_learning_note, owner, body)
            return JSONResponse(saved, headers={"Cache-Control": "no-store"})
        items = await run_in_threadpool(records, owner, request.method, body)
    except ValueError as exc:
        return error(str(exc), 422)
    except (OSError, sqlite3.Error):
        return error("Feedback storage is unavailable. Try again.", 503)
    return JSONResponse({"items": items}, headers={"Cache-Control": "no-store"})


async def classify_note(request: Request):
    raw = await limited_body(request, 32 * 1024)
    if raw is None:
        return error("This expense request is too large.", 413)
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return error("Send a JSON object with a description and mode.", 400)
    if not isinstance(body, dict):
        return error("Send a JSON object with a description and mode.", 400)
    mode = body.get("mode", "purchases")
    if getattr(request.app.state, "purchase_only", False) and mode != "purchases":
        return error("This service supports the Purchase Ensemble only.", 400)
    try:
        async with inference_slot:
            args = (simplify_items,) if mode == "purchases" and body.get("grok_review") is True else ()
            result = await run_in_threadpool(analyze, body.get("description"), mode, *args)
    except ValueError as exc:
        return error(str(exc), 422)
    except (ImportError, FileNotFoundError):
        return error("The selected model or its local dependencies are unavailable. Try another model mode.", 503)
    if mode not in ('purchases', 'plus') and body.get('grok_review') is True:
        result['grok_review'] = await run_in_threadpool(review_note, body['description'])
    owner = profile(request)
    if mode in ("purchases", "plus") and owner:
        try:
            await run_in_threadpool(personalize, owner, result["results"])
        except (OSError, sqlite3.Error):
            result["feedback_warning"] = "Saved corrections unavailable. Showing model predictions."
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


def process_batch(raw, preview_only, column_value, mode="purchases"):
    header, rows = read_csv(raw)
    if preview_only:
        return {"header": header, "rows": rows[:50], "row_count": len(rows)}
    try:
        column = int(column_value)
    except (TypeError, ValueError):
        raise ValueError("Select a description column.") from None
    if not 0 <= column < len(header):
        raise ValueError("Choose a description column from the uploaded CSV.")
    if mode not in ("purchases", "unified"):
        raise ValueError("Choose purchases or unified for CSV analysis.")
    payload, names, preview = classify_csv(header, rows, column,
        predictor=purchase_csv_decisions if mode=="purchases" else None)
    return {"header": names, "rows": preview, "row_count": len(rows), "csv": payload.decode("utf-8")}


async def batch(request):
    if getattr(request.app.state, "purchase_only", False) and request.query_params.get("mode", "purchases") != "purchases":
        return error("This service supports the Purchase Ensemble only.", 400)
    raw = await limited_body(request, CSV_MAX_BYTES)
    if raw is None:
        return error("Choose a CSV no larger than 5 MiB.", 413)
    try:
        async with inference_slot:
            result = await run_in_threadpool(process_batch, raw, request.url.path.endswith("/preview"),
                                             request.query_params.get("column"), request.query_params.get("mode","purchases"))
    except UnicodeDecodeError:
        return error("Save the CSV as UTF-8 and upload it again.", 422)
    except (csv.Error, ValueError) as exc:
        return error(str(exc), 422)
    except (FileNotFoundError, ImportError):
        return error("The selected model or review policy is unavailable.", 503)
    return JSONResponse(result)


async def clarify(request):
    raw = await limited_body(request, 4096)
    if raw is None:
        return error("Reply is too long.", 413)
    try:
        body = json.loads(raw)
    except (UnicodeError, ValueError):
        return error("Send a JSON reply.", 400)
    if not isinstance(body, dict) or body.get("groq_enabled") is not True or body.get("kind") != "musakhan":
        return error("Typed interpretation requires Groq and a supported question.", 422)
    reply = body.get("reply")
    if not isinstance(reply, str) or not 0 < len(reply.strip()) <= 500:
        return error("Enter a reply of up to 500 characters.", 422)
    category = await run_in_threadpool(interpret_musakhan, reply.strip())
    return JSONResponse({"category": category})


app = Starlette(routes=[
    Route("/", home),
    Route("/review", home),
    Route("/api/models", model_list),
    Route("/api/analyze", classify_note, methods=["POST"]),
    Route("/api/feedback", feedback, methods=["GET", "POST", "DELETE"]),
    Route("/api/learning-notes", feedback, methods=["POST"]),
    Route("/api/learning-review", feedback, methods=["GET", "POST"]),
    Route("/api/clarification-labels", feedback, methods=["POST"]),
    Route("/api/learning-comparison", feedback, methods=["POST"]),
    Route("/api/clarify", clarify, methods=["POST"]),
    Route("/api/dictate", dictate, methods=["POST"]),
    Route("/api/batch/preview", batch, methods=["POST"]),
    Route("/api/batch", batch, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=WEB, check_dir=False), name="static"),
])

purchase_app = Starlette(routes=list(app.routes))
purchase_app.state.purchase_only = True
