"""Serve and register the inim-zone-gauge Lovelace card (no manual resource)."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILE = Path(__file__).parent / "www" / "inim-zone-gauge.js"
CARD_URL = f"/{DOMAIN}/inim-zone-gauge.js"
_REGISTERED = f"{DOMAIN}_card_registered"


async def async_register_card(hass: HomeAssistant) -> None:
    """Once per Home Assistant run; best effort, never breaks the setup."""
    if hass.data.get(_REGISTERED) or "frontend" not in hass.config.components:
        return
    try:
        from homeassistant.components.frontend import add_extra_js_url
        from homeassistant.components.http import StaticPathConfig

        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers = False)]
        )
        # the file's mtime busts the browser cache after an update
        version = int(CARD_FILE.stat().st_mtime)
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
        hass.data[_REGISTERED] = True
    except Exception as err:  # noqa: BLE001 - the card is optional
        _LOGGER.debug("inim-zone-gauge card not registered: %s", err)
