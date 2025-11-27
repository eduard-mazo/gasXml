import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, Any, Optional, Set
from base import BaseElement

# Columnas de límites esperadas
COLUMNAS_LIMITES = ["MvLim02U", "MvLim01U", "MvLim01L", "MvLim02L"]

INFO_NAMES: Dict[str, str] = {
    "MvLim02U": "20000006",
    "MvLim01U": "20000005",
    "MvLim01L": "20000003",
    "MvLim02L": "20000004",
}


@dataclass
class Analog(BaseElement):
    ElementType: Optional[str] = None
    ElementText: Optional[str] = None
    Name: Optional[str] = None
    ElementName: Optional[str] = None
    AreaOfResponsibilityId: Optional[str] = None


@dataclass
class AnalogValue(BaseElement):
    InfoName: str = "20000001"
    Name: str = "MvMoment"


@dataclass
class AnalogLimitSet(BaseElement):
    Name: str = "LIMITSET"


@dataclass
class AnalogLimit(BaseElement):
    InfoName: Optional[str] = None
    TimerDuration: str = "30"
    value: str = "0"
    Name: Optional[str] = None


def create_analog(analog_dic: Dict[str, Any]) -> ET.Element:
    required_keys: Set[str] = {"ElementType", "ElementText", "Name", "ElementName", "AreaResponsabilidad"}

    # Verificación de claves
    missing_keys = required_keys - analog_dic.keys()
    if missing_keys:
        print(f"Error: Faltan claves requeridas en Analog: {missing_keys}")
        return ET.Element("Analog")

    # Crear elemento principal
    analog_xml = Analog(
        ElementType=str(analog_dic.get("ElementType")),
        Name=str(analog_dic.get("Name")),
        ElementName=str(analog_dic.get("ElementName")),
        ElementText=str(analog_dic.get("ElementText")),
        AreaOfResponsibilityId=str(analog_dic.get("AreaResponsabilidad")),
    ).to_xml_element()

    # Agregar valor analógico
    analog_xml.append(AnalogValue().to_xml_element())

    # Procesar Límites
    limites_dic = analog_dic.get("LIMITES")
    if isinstance(limites_dic, dict):
        limites_presentes = {lim: limites_dic[lim] for lim in COLUMNAS_LIMITES if lim in limites_dic and limites_dic[lim]}

        if limites_presentes:
            limit_set = AnalogLimitSet().to_xml_element()
            for limite, valor in limites_presentes.items():
                limit_set.append(AnalogLimit(InfoName=INFO_NAMES[limite], Name=limite, value=str(valor)).to_xml_element())
            analog_xml.append(limit_set)

    return analog_xml
