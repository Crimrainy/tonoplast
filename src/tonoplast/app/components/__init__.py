"""UI Components for Tonoplast Cockpit."""

from tonoplast.app.components.header import render_header
from tonoplast.app.components.kpi_header import render_kpi_header
from tonoplast.app.components.perspective_switcher import (
    activate_legacy_mode,
    activate_tonoplast_mode,
    render_perspective_switcher,
)
from tonoplast.app.components.sidebar import render_sidebar

__all__ = [
    "activate_legacy_mode",
    "activate_tonoplast_mode",
    "render_header",
    "render_kpi_header",
    "render_perspective_switcher",
    "render_sidebar",
]
