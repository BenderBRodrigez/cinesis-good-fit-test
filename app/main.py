from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.routers import extract, match, upload

app = FastAPI(title="Cinesis Good Fit Test", version="0.1.0")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


app.include_router(extract.router)
app.include_router(match.router)
app.include_router(upload.router)
