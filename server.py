"""
MCP server for LIVE AutoCAD editing via COM.

Compare this file line-by-line with server.py (the DXF-file version) -
notice the tool *names* and *shapes* are almost identical. That's
intentional: the "CAD reasoning" an LLM needs to do (find the hallway
wall, resize this vertex) doesn't change based on whether we're editing
a file or a live session. Only the engine underneath changes.

Differences from server.py, and why:
  - No `open_drawing(path)` tool - there's no file to open, AutoCAD
    already has a document open. Instead: `connect_to_autocad()`.
  - `save_drawing` has no required path - it can save in place, or
    optionally save-as if you want a new file.
  - Entity type strings are AutoCAD's own names (AcDbPolyline, AcDbLine)
    not DXF's (LWPOLYLINE, LINE) - this is a real gotcha if you're
    writing an LLM prompt that mentions specific type names.

Run with:
    python3 server_live.py
(on Windows, with AutoCAD already open with a drawing loaded)
"""
from mcp.server.fastmcp import FastMCP
from acad_com_engine import LiveAcadSession

mcp = FastMCP("autocad-live-editor")

_session: LiveAcadSession | None = None


@mcp.tool()
def connect_to_autocad() -> str:
    """
    Connect to an already-running AutoCAD instance with a drawing open.
    Must be called before any other tool. AutoCAD must already be open.
    """
    global _session
    _session = LiveAcadSession()
    return f"Connected to AutoCAD. Active document: {_session.doc.Name}, {len(list(_session.msp))} entities in model space."


@mcp.tool()
def list_layers() -> list[str]:
    """List every layer name in the currently active drawing."""
    _require_session()
    return _session.list_layers()


@mcp.tool()
def list_entities(layer: str | None = None, entity_type: str | None = None) -> list[dict]:
    """
    List entities in the active drawing, optionally filtered by layer name
    and/or AutoCAD entity type (e.g. 'AcDbPolyline', 'AcDbBlockReference',
    'AcDbLine', 'AcDbText', 'AcDbArc' - note these are AutoCAD's own type
    names, different from DXF file type names).
    """
    _require_session()
    return _session.list_entities(layer=layer, entity_type=entity_type)


@mcp.tool()
def move_entity(handle: str, dx: float, dy: float) -> str:
    """Move an entity by (dx, dy). This happens live - visible in the AutoCAD window immediately."""
    _require_session()
    _session.move_entity(handle, dx, dy)
    return f"Moved entity {handle} by ({dx}, {dy}) in the live drawing."


@mcp.tool()
def resize_polyline_edge(handle: str, point_index: int, new_x: float | None = None, new_y: float | None = None) -> str:
    """Move a single vertex of a polyline entity - e.g. to widen a hallway. Applies live."""
    _require_session()
    _session.resize_polyline_edge(handle, point_index, new_x, new_y)
    return f"Moved point {point_index} of entity {handle} to (x={new_x}, y={new_y}) in the live drawing."


@mcp.tool()
def change_block(handle: str, new_block_name: str) -> str:
    """Swap a block reference (e.g. a door or window instance) for a different block definition."""
    _require_session()
    _session.change_block(handle, new_block_name)
    return f"Changed entity {handle} to block '{new_block_name}'."


@mcp.tool()
def delete_entity(handle: str) -> str:
    """Delete an entity from the drawing by its handle."""
    _require_session()
    _session.delete_entity(handle)
    return f"Deleted entity {handle}."


@mcp.tool()
def get_pending_changes() -> list[dict]:
    """Return the list of edits made so far in this session, for review."""
    _require_session()
    return _session.diff_summary()


@mcp.tool()
def save_drawing(path: str | None = None) -> str:
    """
    Save the drawing. If path is omitted, saves in place (overwrites the
    current file). If path is given, saves as a new file (Save As).
    """
    _require_session()
    if path:
        _session.save_as(path)
        return f"Saved as {path}."
    else:
        _session.save()
        return "Saved in place."


def _require_session():
    if _session is None:
        raise RuntimeError("Not connected to AutoCAD. Call connect_to_autocad() first.")


if __name__ == "__main__":
    mcp.run()
