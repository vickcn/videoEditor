from __future__ import annotations

from fastapi import APIRouter

from api_server.models import Asset, AssetList, AssetUpdate
from api_server.services.asset_scanner import load_assets, patch_asset, scan_assets

router = APIRouter(prefix="/projects/{project_id}", tags=["assets"])


@router.post("/scan", response_model=AssetList)
def scan_project(project_id: str) -> AssetList:
    return scan_assets(project_id)


@router.get("/assets", response_model=AssetList)
def get_assets(project_id: str) -> AssetList:
    return load_assets(project_id)


@router.patch("/assets/{asset_id}", response_model=Asset)
def update_asset(project_id: str, asset_id: str, payload: AssetUpdate) -> Asset:
    return patch_asset(project_id, asset_id, payload)
