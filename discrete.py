import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, Any, Optional, Set
from base import BaseElement


@dataclass
class Discrete(BaseElement):
    ElementType: Optional[str] = None
    ElementText: Optional[str] = None
    Name: Optional[str] = None
    ElementName: Optional[str] = None
    AreaOfResponsibilityId: Optional[str] = None


@dataclass
class DiscreteValue(BaseElement):
    InfoName: str = "120000003"
    Name: str = "Status"


def create_discrete(discrete_dic: Dict[str, Any]) -> ET.Element:
    required_keys: Set[str] = {"ElementType", "ElementText", "Name", "ElementName", "AreaResponsabilidad"}

    missing_keys = required_keys - discrete_dic.keys()
    if missing_keys:
        print(f"Error: Faltan claves en Discrete: {missing_keys}")
        return ET.Element("Discrete")

    discrete = Discrete(
        ElementType=str(discrete_dic["ElementType"]),
        Name=str(discrete_dic["Name"]),
        ElementName=str(discrete_dic["ElementName"]),
        ElementText=str(discrete_dic["ElementText"]),
        AreaOfResponsibilityId=str(discrete_dic.get("AreaResponsabilidad")),
    )

    # Lógica de InfoName
    try:
        element_name_int = int(discrete_dic["ElementName"])
    except (ValueError, TypeError):
        element_name_int = 0

    special_ids = {2039, 2071, 3827, 3809, 3810, 3019}
    info_name = "60000003" if element_name_int in special_ids else "120000003"

    discrete_xml = discrete.to_xml_element()
    discrete_xml.append(DiscreteValue(InfoName=info_name).to_xml_element())

    return discrete_xml
