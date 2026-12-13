from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core.security import PathSecurityError, safe_resolve_path

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "root_dir": str(settings.root_dir),
    }


if settings.frontend_dist.exists():
    if (assets_dir := settings.frontend_dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        try:
            file_path = safe_resolve_path(settings.frontend_dist, full_path)
        except PathSecurityError as exc:
            raise HTTPException(status_code=403, detail="Access denied") from exc

        target = file_path if file_path.is_file() else settings.frontend_dist / "index.html"
        return FileResponse(target)
