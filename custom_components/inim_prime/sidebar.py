"""Sidebar entries, both optional (integration options, General parameters).

* "Allarme" (url /inim-prime-pannello, on by default): our own panel,
  www/inim-alarm-panel.js, registered as a custom panel.
* "Allarme (plancia)" (url /inim-prime, off by default): a Lovelace dashboard
  whose default content is the ``custom:inim-prime`` strategy. It behaves like
  a dashboard made by the user in storage mode: "Take control" and edits are
  saved (in .storage/lovelace.inim_prime), so a customised dashboard survives
  restarts.

An entry is shown when at least one loaded config entry wants it. Both are
best effort: the dashboard uses Lovelace internals that Home Assistant may
change, so a failure is logged at debug level and the setup goes on.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .flow.const import OptionsKey

_LOGGER = logging.getLogger(__name__)

DASHBOARD_URL_PATH = "inim-prime"
DASHBOARD_TITLE = {"it": "Allarme (plancia)", "en": "Alarm (dashboard)"}
DASHBOARD_ICON = "mdi:view-dashboard-variant"
DASHBOARD_STORAGE_ID = "inim_prime"
DEFAULT_DASHBOARD = {"strategy": {"type": "custom:inim-prime"}}

PANEL_URL_PATH = "inim-prime-pannello"
PANEL_TITLE = {"it": "Allarme", "en": "Alarm"}
PANEL_ICON = "mdi:shield-home"
PANEL_ELEMENT = "inim-alarm-panel"
PANEL_FILE = Path(__file__).parent / "www" / "inim-alarm-panel.js"
PANEL_URL = f"/{DOMAIN}/inim-alarm-panel.js"

_STATE = f"{DOMAIN}_sidebar"


def _title(hass: HomeAssistant, titles: dict[str, str]) -> str:
    return titles["it" if str(hass.config.language or "").lower().startswith("it") else "en"]


def _wanted(hass: HomeAssistant, unloading: str | None) -> tuple[bool, bool]:
    """(panel, dashboard): wanted by at least one loaded entry."""
    panel = dashboard = False
    for entry in hass.config_entries.async_entries(DOMAIN):
        # an entry calls this at the end of its own setup, still "in progress"
        if entry.entry_id == unloading or entry.state not in (
            ConfigEntryState.LOADED, ConfigEntryState.SETUP_IN_PROGRESS
        ):
            continue
        panel |= entry.options.get(OptionsKey.SIDEBAR_PANEL, True) is not False
        dashboard |= bool(entry.options.get(OptionsKey.SIDEBAR_DASHBOARD, False))
    return panel, dashboard


async def async_update_sidebar(hass: HomeAssistant, unloading: str | None = None) -> None:
    """Add or remove the sidebar entries to match the options."""
    if "frontend" not in hass.config.components:
        return
    state = hass.data.setdefault(_STATE, {"panel": False, "dashboard": False, "static": False})
    want_panel, want_dashboard = _wanted(hass, unloading)
    if not state["static"]:
        # the panel's script also holds the dashboard card (custom:inim-alarm-card):
        # served even with the sidebar panel turned off
        hass.http.register_view(_PanelScriptView())
        state["static"] = True
    try:
        if want_panel and not state["panel"]:
            await _async_register_panel(hass, state)
            state["panel"] = True
        elif not want_panel and state["panel"]:
            _remove_panel(hass, PANEL_URL_PATH)
            state["panel"] = False
    except Exception as err:  # noqa: BLE001 - optional
        _LOGGER.debug("Sidebar panel not updated: %r", err)
    try:
        if want_dashboard and not state["dashboard"]:
            state["dashboard"] = _register_dashboard(hass)
        elif not want_dashboard and state["dashboard"]:
            _remove_dashboard(hass)
            state["dashboard"] = False
    except Exception as err:  # noqa: BLE001 - optional
        _LOGGER.debug("Sidebar dashboard not updated: %r", err)


def _remove_panel(hass: HomeAssistant, url_path: str) -> None:
    from homeassistant.components import frontend

    frontend.async_remove_panel(hass, url_path, warn_if_unknown = False)


def _register_dashboard(hass: HomeAssistant) -> bool:
    from homeassistant.components import frontend
    from homeassistant.components.lovelace.const import LOVELACE_DATA
    from homeassistant.components.lovelace.dashboard import LovelaceStorage

    data = hass.data.get(LOVELACE_DATA)
    if data is None:
        return False
    if DASHBOARD_URL_PATH in data.dashboards or frontend.async_panel_exists(hass, DASHBOARD_URL_PATH):
        # the user already has a dashboard at this address: keep it
        _LOGGER.debug("Dashboard /%s already exists, not replaced", DASHBOARD_URL_PATH)
        return False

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

    title = _title(hass, DASHBOARD_TITLE)
    data.dashboards[DASHBOARD_URL_PATH] = InimDashboard(
        hass,
        {
            "id": DASHBOARD_STORAGE_ID,
            "url_path": DASHBOARD_URL_PATH,
            "title": title,
            "icon": DASHBOARD_ICON,
            "show_in_sidebar": True,
            "require_admin": False,
        },
    )
    frontend.async_register_built_in_panel(
        hass,
        "lovelace",
        sidebar_title = title,
        sidebar_icon = DASHBOARD_ICON,
        frontend_url_path = DASHBOARD_URL_PATH,
        config = {"mode": "storage"},
        require_admin = False,
    )
    return True


def _remove_dashboard(hass: HomeAssistant) -> None:
    from homeassistant.components.lovelace.const import LOVELACE_DATA

    _remove_panel(hass, DASHBOARD_URL_PATH)
    data = hass.data.get(LOVELACE_DATA)
    if data is not None:
        data.dashboards.pop(DASHBOARD_URL_PATH, None)


class _PanelScriptView(HomeAssistantView):
    """The panel's script, revalidated by the browser at every load ("no-cache",
    304 when unchanged): an updated panel shows up with a page reload."""

    url = PANEL_URL
    name = f"{DOMAIN}:panel_script"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        return web.FileResponse(PANEL_FILE, headers = {"Cache-Control": "no-cache"})


async def _async_register_panel(hass: HomeAssistant, state: dict) -> None:
    from homeassistant.components import frontend

    if frontend.async_panel_exists(hass, PANEL_URL_PATH):
        return
    version = int(PANEL_FILE.stat().st_mtime)
    frontend.async_register_built_in_panel(
        hass,
        "custom",
        sidebar_title = _title(hass, PANEL_TITLE),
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
