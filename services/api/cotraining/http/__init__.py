"""The HTTP surface: FastAPI app and routers (ARCHITECTURE 2.2).

W0 serves only ``GET /health``; it reads no database and no storage. Product routes will live
under ``/v1``.
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="CoTraining API", version="0.0.0")


class HealthResponse(BaseModel):
    """The liveness answer."""

    status: Literal["ok"]


@app.get("/health", response_model=HealthResponse, operation_id="getHealth", tags=["health"])
def get_health() -> HealthResponse:
    """Liveness: the process is up and serving."""
    return HealthResponse(status="ok")
