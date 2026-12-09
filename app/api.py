from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from src.language_predict import explain_language
from src.predict import UnrecognizedDescription


async def predict(request: Request):
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        return JSONResponse({"error": "Expected a JSON body."}, status_code=400)
    description = body.get("description") if isinstance(body, dict) else None
    if not isinstance(description, str) or not description.strip():
        return JSONResponse({"error": "Provide a nonempty description string."}, status_code=422)
    try:
        result = await run_in_threadpool(explain_language, description, "unified")
    except UnrecognizedDescription as error:
        return JSONResponse({"error": str(error)}, status_code=422)
    return JSONResponse({"category": result["category"], "confidence": result["confidence"]})


app = Starlette(routes=[Route("/predict", predict, methods=["POST"])])
