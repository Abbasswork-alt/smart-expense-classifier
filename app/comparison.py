"""Local web app for comparing the notebook's three validation winners."""
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.model_comparison import compare_expense, load_bundle
from src.predict import UnrecognizedDescription

WEB = Path(__file__).resolve().parent / "comparison_web"
MISSING = "Run the model comparison notebook to generate the three trained models."


async def home(request: Request):
    return FileResponse(WEB / "index.html")


async def models(request: Request):
    try:
        bundle = await run_in_threadpool(load_bundle)
    except FileNotFoundError:
        return JSONResponse({"error": MISSING}, status_code=503)
    return JSONResponse({"models": list(bundle["models"]), "classes": list(bundle["classes"])})


async def compare(request: Request):
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        return JSONResponse({"error": "Provide a JSON object with a description."}, status_code=400)
    try:
        description = body.get("description") if isinstance(body, dict) else None
        results = await run_in_threadpool(compare_expense, description)
    except UnrecognizedDescription as error:
        return JSONResponse({"error": str(error)}, status_code=422)
    except FileNotFoundError:
        return JSONResponse({"error": MISSING}, status_code=503)
    return JSONResponse({"results": results})


app = Starlette(routes=[
    Route("/", home),
    Route("/models", models),
    Route("/compare", compare, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=WEB), name="static"),
])
