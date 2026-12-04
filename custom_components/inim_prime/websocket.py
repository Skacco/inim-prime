"""Websocket command for the dashboard strategies (inim-prime, inim-allarme,
inim-terminali, inim-uscite, inim-termostati, inim-radio): which entity plays which part, found by unique id, so the
generated dashboards keep working when entities are renamed."""
from __future__ import annotations

import re

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_REGISTERED = f"{DOMAIN}_ws_registered"
# outputs/shutters shown on the panel's main page: {entry_id: [entity_id, ...]}
_FAVORITES = f"{DOMAIN}_favorites"
_FAVORITES_STORE = f"{DOMAIN}.favorites"

# unique id suffix (after "<serial>_") -> role
_PANEL_ROLES = {
    "alarm_panel": "alarm_panel",
    "alarm_panel_native": "alarm_panel_native",
    "alarm_panel_pin": "alarm_panel_pin",
    "alarm_panel_native_pin": "alarm_panel_pin",
    "active_scenario": "active_scenario",
    "panel_supply_voltage": "supply_voltage",
    "count_bypassed_zones": "bypassed_zones",
    "count_zone_alarm_memories": "zone_alarm_memories",
    "count_partition_alarm_memories": "partition_alarm_memories",
    "disable_all_zone_bypasses": "reset_bypasses",
    "reset_all_partition_memories": "reset_memories",
    "panel_log_events": "log_events",
    "gsm_operator": "gsm_operator",
    "gsm_signal_strength": "gsm_signal",
    "gsm_credit": "gsm_credit",
}
_ZONE = re.compile(r"^zone_(\d+)_(triggered|esclusione|alarm_memory)$")
_LINE = re.compile(r"^line_(\d+)(_config)?$")
_OUTPUT = re.compile(r"^output_(\d+)$")
_SHUTTER = re.compile(r"^shutter_(\d+)$")
_THERMOSTAT = re.compile(r"^thermostat_(\d+)$")
_RADIO = re.compile(r"^radio_(\d+)_(field|battery)$")
_PARTITION = re.compile(r"^partition_(\d+)_(stato|arming_status|alarm_memory|reset_memory)$")
_FAULT_PREFIX = "panel_system_fault_"


@callback
def async_register(hass: HomeAssistant) -> None:
    if hass.data.get(_REGISTERED):
        return
    websocket_api.async_register_command(hass, ws_dashboard_entities)
    websocket_api.async_register_command(hass, ws_set_favorites)
    hass.data[_REGISTERED] = True


async def _favorites(hass: HomeAssistant) -> dict:
    fav = hass.data.get(_FAVORITES)
    if fav is None:
        store = Store(hass, 1, _FAVORITES_STORE)
        fav = {"store": store, "data": await store.async_load() or {}}
        hass.data[_FAVORITES] = fav
    return fav


def entities_for_entry(hass: HomeAssistant, entry) -> dict:
    serial = entry.data["serial_number"]
    prefix = f"{serial}_"
    registry = er.async_get(hass)
    panel: dict[str, str] = {}
    faults: list[str] = []
    zones: dict[int, dict] = {}
    lines: dict[int, dict] = {}
    outputs: dict[int, dict] = {}
    shutters: dict[int, dict] = {}
    thermostats: dict[int, dict] = {}
    radio: dict[int, dict] = {}
    partitions: dict[int, dict] = {}
    # entities a person can arm/disarm with (scenario buttons, alarm panels):
    # the panel reads their context to tell which HA user did it
    commands: list[str] = []
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.disabled_by is None and entity.domain in ("button", "select", "alarm_control_panel"):
            commands.append(entity.entity_id)
        if entity.disabled_by is not None or not entity.unique_id.startswith(prefix):
            continue
        key = entity.unique_id[len(prefix):]
        if key in _PANEL_ROLES:
            panel[_PANEL_ROLES[key]] = entity.entity_id
        elif key.startswith(_FAULT_PREFIX):
            faults.append(entity.entity_id)
        elif match := _ZONE.match(key):
            zone = zones.setdefault(int(match[1]), {"zone_id": int(match[1])})
            zone[{"triggered": "state", "esclusione": "bypass", "alarm_memory": "alarm_memory"}[match[2]]] = entity.entity_id
        elif match := _PARTITION.match(key):
            part = partitions.setdefault(int(match[1]), {"partition_id": int(match[1])})
            role = {"stato": "state", "arming_status": "arming",
                    "alarm_memory": "alarm_memory", "reset_memory": "reset_memory"}[match[2]]
            part[role] = entity.entity_id
            if role == "state":
                # "CASA Stato" -> "CASA"
                part["name"] = (entity.name or entity.original_name or "").removesuffix(" Stato")
        elif match := _LINE.match(key):
            line = lines.setdefault(int(match[1]), {"terminal_id": int(match[1])})
            line["configuration" if match[2] else "resistance"] = entity.entity_id
        elif match := _OUTPUT.match(key):
            outputs[int(match[1])] = {
                "output_id": int(match[1]), "entity": entity.entity_id,
                "name": entity.name or entity.original_name,
            }
        elif match := _RADIO.match(key):
            device = radio.setdefault(int(match[1]), {"terminal_id": int(match[1])})
            device[match[2]] = entity.entity_id
            if match[2] == "field":
                # "POGGIOLO EST campo radio" -> "POGGIOLO EST"
                name = entity.name or entity.original_name or ""
                device["name"] = name.removesuffix(" campo radio")
        elif match := _THERMOSTAT.match(key):
            thermostats[int(match[1])] = {
                "index": int(match[1]), "entity": entity.entity_id,
                "name": entity.name or entity.original_name,
            }
        elif match := _SHUTTER.match(key):
            shutters[int(match[1])] = {
                "module": int(match[1]), "entity": entity.entity_id,
                "name": entity.name or entity.original_name,
            }
    firmware = model = None
    try:
        gateway = entry.runtime_data.gateway
        adapter = getattr(gateway, "native_adapter", None) or getattr(gateway, "smartliving_adapter", None)
        if adapter is not None:
            firmware, model = adapter.panel_firmware_and_model
    except Exception:  # noqa: BLE001 - informative only
        pass
    native_panel = panel.pop("alarm_panel_native", None)
    if "alarm_panel" not in panel and native_panel:
        panel["alarm_panel"] = native_panel
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "model": model,
        "firmware": firmware,
        "panel": panel,
        "faults": sorted(faults),
        "partitions": [partitions[k] for k in sorted(partitions) if "state" in partitions[k]],
        "zones": [zones[k] for k in sorted(zones) if "state" in zones[k]],
        "terminals": [lines[k] for k in sorted(lines) if "resistance" in lines[k]],
        "outputs": [outputs[k] for k in sorted(outputs)],
        "shutters": [shutters[k] for k in sorted(shutters)],
        "thermostats": [thermostats[k] for k in sorted(thermostats)],
        "radio": [radio[k] for k in sorted(radio) if "field" in radio[k]],
        "commands": commands,
    }


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/dashboard_entities",
    vol.Optional("entry_id"): str,
})
@websocket_api.async_response
async def ws_dashboard_entities(hass: HomeAssistant, connection, msg: dict) -> None:
    entries = [
        entry for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
        and ("entry_id" not in msg or entry.entry_id == msg["entry_id"])
    ]
    favorites = (await _favorites(hass))["data"]
    panels = []
    for entry in entries:
        panel = entities_for_entry(hass, entry)
        panel["favorites"] = favorites.get(entry.entry_id, [])
        panels.append(panel)
    connection.send_result(msg["id"], {"panels": panels})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/set_favorites",
    vol.Required("entry_id"): str,
    vol.Required("entities"): [str],
})
@websocket_api.async_response
async def ws_set_favorites(hass: HomeAssistant, connection, msg: dict) -> None:
    """Outputs and shutters shown on the main page of the sidebar panel (shared by all users)."""
    fav = await _favorites(hass)
    fav["data"][msg["entry_id"]] = list(dict.fromkeys(msg["entities"]))
    await fav["store"].async_save(fav["data"])
    connection.send_result(msg["id"], {"entities": fav["data"][msg["entry_id"]]})
