from .entities.gsm import GSMSupplyVoltageSensor, GSMOperatorSensor, GSMSignalStrengthSensor, GSMCreditSensor
from .entities.panel import PanelSupplyVoltageSensor, BypassedZonesCountSensor, ZonesAlarmMemoryCountSensor, \
    PartitionsAlarmMemoryCountSensor
from .entities.partition import PartitionStateSensor
from .entities.zone import ZoneStateSensor
from .entities.scenario import ActiveScenarioSensor
from .entities.thermostat import ThermostatTemperatureSensor
from .entities.line_resistance import LineConfigurationSensor, LineResistanceSensor
from .entities.radio import RadioBatterySensor, RadioFieldSensor
from .runtime_data import InimPrimeConfigEntry


async def async_setup_entry(hass, entry: InimPrimeConfigEntry, async_add_entities):
    zones_coordinator = entry.runtime_data.coordinators.zones
    partitions_coordinator = entry.runtime_data.coordinators.partitions
    gsm_coordinator = entry.runtime_data.coordinators.gsm
    system_faults_coordinator = entry.runtime_data.coordinators.system_faults
    scenarios_coordinator = entry.runtime_data.coordinators.scenarios

    entities = []

    if zones_coordinator is not None:
        for zone in zones_coordinator.gateway.zones.values():
            entities.append(ZoneStateSensor(zones_coordinator, zone))

        entities.append(BypassedZonesCountSensor(zones_coordinator))
        entities.append(ZonesAlarmMemoryCountSensor(zones_coordinator))

    if partitions_coordinator is not None:
        for partition in partitions_coordinator.gateway.partitions.values():
            entities.append(PartitionStateSensor(partitions_coordinator, partition))

        entities.append(PartitionsAlarmMemoryCountSensor(partitions_coordinator))

    if system_faults_coordinator is not None:
        entities.append(PanelSupplyVoltageSensor(system_faults_coordinator))

    if gsm_coordinator is not None:
        entities.append(GSMSupplyVoltageSensor(gsm_coordinator))
        entities.append(GSMOperatorSensor(gsm_coordinator))
        entities.append(GSMSignalStrengthSensor(gsm_coordinator))
        entities.append(GSMCreditSensor(gsm_coordinator))

    if scenarios_coordinator is not None:
        entities.append(ActiveScenarioSensor(scenarios_coordinator))

    thermostats_coordinator = entry.runtime_data.coordinators.thermostats
    if thermostats_coordinator is not None:
        for thermostat in thermostats_coordinator.gateway.thermostats.values():
            entities.append(ThermostatTemperatureSensor(
                thermostats_coordinator, thermostat.index, thermostat.name,
            ))

    lines_coordinator = entry.runtime_data.coordinators.line_resistances
    if lines_coordinator is not None:
        gateway = lines_coordinator.gateway
        for line in gateway.line_resistances.values():
            labels = [
                zone.label for zone in (gateway.get_zone(zone_id) for zone_id in line.zone_ids)
                if zone is not None
            ]
            entities.append(LineResistanceSensor(lines_coordinator, line, labels))
            entities.append(LineConfigurationSensor(lines_coordinator, line, labels))

    radio_coordinator = entry.runtime_data.coordinators.radio
    if radio_coordinator is not None:
        gateway = radio_coordinator.gateway
        for terminal_id in gateway.radio:
            zone = gateway.get_zone(terminal_id)
            label = zone.label if zone is not None and zone.label else f"Terminale {terminal_id}"
            entities.append(RadioFieldSensor(radio_coordinator, terminal_id, label))
            entities.append(RadioBatterySensor(radio_coordinator, terminal_id, label))

    async_add_entities(entities)  # coordinators already refreshed before setup
