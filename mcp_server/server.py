from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from mcp_server.client import api_get, api_post

mcp = FastMCP("AI Auto Editor Workstation")


@mcp.tool
def create_project(project_id: str, title: str | None = None, source_dirs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Create a local editing project. source_dirs can point to scattered folders without copying files."""
    return api_post("/projects", {"project_id": project_id, "title": title, "source_dirs": source_dirs or []})


@mcp.tool
def add_project_source(project_id: str, path: str, alias: str | None = None, recursive: bool = True, enabled: bool = True) -> dict[str, Any]:
    """Register an external folder as a media source for this project."""
    return api_post(f"/projects/{project_id}/sources", {"path": path, "alias": alias, "recursive": recursive, "enabled": enabled})


@mcp.tool
def scan_project_assets(project_id: str) -> dict[str, Any]:
    """Scan project input folders plus registered external source_dirs and build assets.json."""
    return api_post(f"/projects/{project_id}/scan")


@mcp.tool
def get_project_assets(project_id: str) -> dict[str, Any]:
    """Return scanned assets for a project."""
    return api_get(f"/projects/{project_id}/assets")


@mcp.tool
def create_rough_timeline(project_id: str, max_items: int = 30, photo_duration: float = 3.0) -> dict[str, Any]:
    """Create a simple placeholder edit_plan.json from scanned assets."""
    return api_post(f"/projects/{project_id}/timeline/auto?max_items={max_items}&photo_duration={photo_duration}")


@mcp.tool
def get_timeline(project_id: str) -> dict[str, Any]:
    """Read edit_plan.json for a project."""
    return api_get(f"/projects/{project_id}/timeline")


@mcp.tool
def update_timeline(project_id: str, timeline_payload: dict[str, Any]) -> dict[str, Any]:
    """Replace the timeline. Payload should include timeline, resolution, fps, and meta."""
    return api_post(f"/projects/{project_id}/timeline", timeline_payload)


@mcp.tool
def timeline_operation(project_id: str, operation: dict[str, Any]) -> dict[str, Any]:
    """Apply one clip operation: insert, remove, trim, move, replace, lock, unlock."""
    return api_post(f"/projects/{project_id}/timeline/operation", operation)


@mcp.tool
def render_preview(project_id: str, start: float | None = None, end: float | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Render a local preview range. Use dry_run=True to inspect FFmpeg commands without creating video."""
    return api_post(f"/projects/{project_id}/preview-range", {"start": start, "end": end, "dry_run": dry_run})


@mcp.tool
def render_final_rough_cut(project_id: str, output_name: str = "rough_cut.mp4", dry_run: bool = False) -> dict[str, Any]:
    """Render the current timeline to output/rough_cut.mp4 or a custom file name."""
    return api_post(f"/projects/{project_id}/render", {"output_name": output_name, "dry_run": dry_run})


if __name__ == "__main__":
    mcp.run()
