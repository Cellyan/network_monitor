from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.routers import comments, devices, interfaces, network, subnets, topology, unknown_devices
from app.seed import ensure_topology_nodes_have_devices, seed_initial_topology


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Lab Network Equipment Dashboard", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

    @app.on_event("startup")
    def on_startup() -> None:
        init_db()
        with SessionLocal() as db:
            seed_initial_topology(db)
            ensure_topology_nodes_have_devices(db)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(devices.router)
    app.include_router(interfaces.router)
    app.include_router(subnets.router)
    app.include_router(topology.router)
    app.include_router(comments.router)
    app.include_router(network.router)
    app.include_router(unknown_devices.router)
    return app


app = create_app()
