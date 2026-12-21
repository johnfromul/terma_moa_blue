"""Language catalogs and the b4 automation contract, without HA or radio writes."""
from dataclasses import dataclass
import importlib
import json
from pathlib import Path
import re
import sys
from types import ModuleType, SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1] / "custom_components/terma_moa_blue"
LANGUAGES = {"cs", "en", "sk", "de", "fr", "it", "es", "pl"}
CATALOGS = {p.stem: json.loads(p.read_text()) for p in (ROOT / "translations").glob("*.json")}
JS = (ROOT / "thermostat.js").read_text()
CARDS = json.JSONDecoder().raw_decode(JS.split("const messages = ", 1)[1])[0]


def structure(tree):
    """Match both field paths and interpolation variables."""
    if isinstance(tree, dict):
        return {key: structure(val) for key, val in tree.items()}
    assert isinstance(tree, str) and tree.strip()
    return sorted(re.findall(r"{\w+}", tree))


@dataclass(kw_only=True)
class Description:
    key: str
    name: str | None = None
    translation_key: str | None = None
    device_class: str | None = None
    state_class: str | None = None
    native_unit_of_measurement: str | None = None
    options: list[str] | None = None
    icon: str | None = None


class Wrapper:
    def __class_getitem__(cls, arg):
        return cls

    def __init__(self, coord):
        self.coordinator = coord


def platforms(root):
    """Exercise the actual constructors and mode values with simulated HA imports."""
    pkg = ModuleType("test_terma_entities")
    pkg.__path__ = [str(root)]
    with patch.dict(sys.modules, {
        pkg.__name__: pkg,
        pkg.__name__ + ".coordinator": NS(TermaMoaBlueCoordinator=object),
        pkg.__name__ + ".thermostat": NS(CONTROL="terma_moa_blue_thermostats"),
        "homeassistant.components.sensor": NS(
            SensorDeviceClass=NS(TEMPERATURE="temperature", ENUM="enum"),
            SensorEntity=object, SensorEntityDescription=Description,
            SensorStateClass=NS(MEASUREMENT="measurement")),
        "homeassistant.components.climate": NS(
            ClimateEntity=object, ClimateEntityFeature=NS(TARGET_TEMPERATURE=1, TURN_OFF=2),
            HVACAction=object, HVACMode=NS(OFF="off", HEAT="heat")),
        "homeassistant.config_entries": NS(ConfigEntry=object),
        "homeassistant.const": NS(ATTR_TEMPERATURE="temperature", UnitOfTemperature=NS(CELSIUS="°C")),
        "homeassistant.core": NS(HomeAssistant=object, callback=lambda f: f),
        "homeassistant.exceptions": NS(HomeAssistantError=Exception),
        "homeassistant.helpers.entity_platform": NS(AddEntitiesCallback=object),
        "homeassistant.helpers.update_coordinator": NS(CoordinatorEntity=Wrapper),
    }):
        return tuple(importlib.import_module(pkg.__name__ + "." + m) for m in ("climate", "sensor"))


class Localization(TestCase):
    def test_complete_languages(self):
        self.assertEqual(LANGUAGES, set(CARDS))
        self.assertEqual(LANGUAGES | {"es-419"}, set(CATALOGS))
        self.assertEqual(CATALOGS["es-419"], CATALOGS["es"])
        self.assertEqual(json.loads((ROOT / "strings.json").read_text()), CATALOGS["en"])
        for locale, catalog in CATALOGS.items():
            self.assertEqual(structure(catalog), structure(CATALOGS["en"]), locale)
        for locale, card in CARDS.items():
            self.assertEqual(structure(card), structure(CARDS["en"]), locale)
            self.assertEqual(card["entities"], {
                key: item["name"] for group in CATALOGS[locale]["entity"].values()
                for key, item in group.items()
            })
            for key, val in card.items():
                if key.startswith("error_"):
                    self.assertEqual(val, CATALOGS[locale]["exceptions"][key[6:]]["message"])
        for key in re.findall(r"""\b(?:t|text|pickerText)\(["'](\w+)["']""", JS):
            self.assertIn(key, CARDS["en"])

    def test_actions_and_errors(self):
        service = yaml.safe_load((ROOT / "services.yaml").read_text())["thermostat"]
        fields = service["fields"]
        self.assertEqual(set(fields), {"mode","heaters","sensor","room","element","hysteresis"})
        select = fields["mode"]["selector"]["select"]
        self.assertEqual(set(select["options"]), {"auto","manual","off","preset","adjust"})
        en = CATALOGS["en"]
        self.assertEqual(set(fields), set(en["services"]["thermostat"]["fields"]))
        self.assertEqual(set(select["options"]), set(en["selector"][select["translation_key"]]["options"]))
        sources = "\n".join(p.read_text() for p in ROOT.glob("*.py"))
        errors = set(re.findall(r'translation_domain=DOMAIN, translation_key="(\w+)"', sources))
        self.assertEqual(errors, set(en["exceptions"]))
        pairing = set(re.findall(r'PairingError\("([a-z_]+)"', sources))
        self.assertEqual(pairing | {"unknown"}, set(en["config"]["error"]))

    def test_original_ids_and_states(self):
        climate, sensor = platforms(ROOT)
        keys = ["room_climate", "element_climate", "current_room_temperature",
                "target_room_temperature", "current_element_temperature",
                "target_element_temperature", "operating_mode"]
        original = ["Room Temperature", "Element Temperature", "Current Room Temperature",
                    "Target Room Temperature", "Current Element Temperature",
                    "Target Element Temperature", "Operating Mode"]
        for address in ("00:11:22:33:44:55", "00:11:22:33:44:66"):
            coord = NS(device=NS(name="Terma", address=address))
            entities = [climate.TermaMoaBlueClimate(coord, room) for room in (True, False)]
            entities += [sensor.TermaMoaBlueSensor(coord, desc) for desc in sensor.SENSORS]
            self.assertEqual([x._attr_unique_id for x in entities], [address + "_" + k for k in keys])
            self.assertEqual([x.suggested_object_id for x in entities], original)
            for i, entity in enumerate(entities):
                self.assertEqual(entity._attr_device_info["identifiers"], {("terma_moa_blue", address)})
                self.assertTrue(entity._attr_has_entity_name)
                self.assertFalse(hasattr(entity, "_attr_name"))
                key = entity._attr_translation_key if i < 2 else entity.entity_description.translation_key
                self.assertEqual(key, keys[i])
                domain = "climate" if i < 2 else "sensor"
                self.assertEqual(CATALOGS["en"]["entity"][domain][key]["name"], original[i])
            modes = CATALOGS["en"]["entity"]["sensor"]["operating_mode"]["state_attributes"]["mode"]["state"]
            self.assertEqual(set(modes), {m.name.lower() for m in climate.OperatingMode})
            coord.device.mode = None
            self.assertIsNone(entities[-1].extra_state_attributes)
            self.assertIsNone(entities[-1].native_value)
            self.assertTrue(all(x.extra_state_attributes is None for x in entities[2:-1]))
            for mode in climate.OperatingMode:
                coord.device.mode = mode
                self.assertEqual(entities[-1].native_value, mode.name)
                self.assertEqual(entities[-1].extra_state_attributes, {"mode": mode.name.lower()})
                for entity in entities[:2]:
                    self.assertIn(entity.hvac_mode, ("off", "heat"))
