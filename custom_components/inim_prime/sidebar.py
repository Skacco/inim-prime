"""Sidebar entries: the automatic dashboard and the alarm panel.

* "Allarme": a Lovelace dashboard (url /inim-prime) whose default content is
  the ``custom:inim-prime`` strategy. It behaves like a dashboard made by the
  user in storage mode: "Take control" and edits are saved (in
  .storage/lovelace.inim_prime), so a customised dashboard survives restarts.
* "Allarme (prova)": a custom panel (url /inim-prime-pannello) drawn by our
  own web component, www/inim-alarm-panel.js.

Both are best effort: the dashboard uses Lovelace internals that Home
Assistant may change, so any failure is logged at debug level and the setup
goes on without the entry.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DASHBOARD_URL_PATH = "inim-prime"
DASHBOARD_TITLE = "Allarme"
DASHBOARD_ICON = "mdi:shield-home"
DASHBOARD_STORAGE_ID = "inim_prime"
DEFAULT_DASHBOARD = {"strategy": {"type": "custom:inim-prime"}}

PANEL_URL_PATH = "inim-prime-pannello"
PANEL_TITLE = "Allarme"
PANEL_ICON = "mdi:shield-lock"
PANEL_ELEMENT = "inim-alarm-panel"
PANEL_FILE = Path(__file__).parent / "www" / "inim-alarm-panel.js"
PANEL_URL = f"/{DOMAIN}/inim-alarm-panel.js"

_REGISTERED = f"{DOMAIN}_sidebar_registered"


async def async_register_sidebar(hass: HomeAssistant) -> None:
    """Once per Home Assistant run."""
    if hass.data.get(_REGISTERED) or "frontend" not in hass.config.components:
        return
    hass.data[_REGISTERED] = True
    # the generated Lovelace dashboard is no longer put in the sidebar by default:
    # the panel is the main entry, the strategy stays available for own dashboards
    try:
        await _async_register_panel(hass)
    except Exception as err:  # noqa: BLE001 - optional
        _LOGGER.debug("Sidebar panel not registered: %r", err)


async def _async_register_dashboard(hass: HomeAssistant) -> None:
    from homeassistant.components import frontend
    from homeassistant.components.lovelace.const import LOVELACE_DATA
    from homeassistant.components.lovelace.dashboard import LovelaceStorage

    data = hass.data.get(LOVELACE_DATA)
    if data is None:
        return
    if DASHBOARD_URL_PATH in data.dashboards or frontend.async_panel_exists(hass, DASHBOARD_URL_PATH):
        # the user already has a dashboard at this address: keep it
        _LOGGER.debug("Dashboard /%s already exists, not replaced", DASHBOARD_URL_PATH)
        return

    class InimDashboard(LovelaceStorage):
        """Storage dashboard whose content defaults to our strategy."""

        async def _load(self) -> dict[str, Any]:
            data = await self._store.async_load()
            self._data = data if data and data.get("config") else {"config": dict(DEFAULT_DASHBOARD)}
            return self._data

        async def async_delete(self) -> None:
            # "delete" brings the generated dashboard back
            await self._store.async_remove()
            self._data = None
            self._json_config = None
            self._config_updated()

    data.dashboards[DASHBOARD_URL_PATH] = InimDashboard(
        hass,
        {
            "id": DASHBOARD_STORAGE_ID,
            "url_path": DASHBOARD_URL_PATH,
            "title": DASHBOARD_TITLE,
            "icon": DASHBOARD_ICON,
            "show_in_sidebar": True,
            "require_admin": False,
        },
    )
    frontend.async_register_built_in_panel(
        hass,
        "lovelace",
        sidebar_title = DASHBOARD_TITLE,
        sidebar_icon = DASHBOARD_ICON,
        frontend_url_path = DASHBOARD_URL_PATH,
        config = {"mode": "storage"},
        require_admin = False,
    )


async def _async_register_panel(hass: HomeAssistant) -> None:
    from homeassistant.components import frontend
    from homeassistant.components.http import StaticPathConfig

    if frontend.async_panel_exists(hass, PANEL_URL_PATH):
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(PANEL_URL, str(PANEL_FILE), cache_headers = False)]
    )
    version = int(PANEL_FILE.stat().st_mtime)
    frontend.async_register_built_in_panel(
        hass,
        "custom",
        sidebar_title = PANEL_TITLE,
        sidebar_icon = PANEL_ICON,
        frontend_url_path = PANEL_URL_PATH,
        require_admin = False,
        config = {
            "_panel_custom": {
                "name": PANEL_ELEMENT,
                "module_url": f"{PANEL_URL}?v={version}",
                "embed_iframe": False,
                "trust_external": False,
            }
        },
    )
