import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional, Dict, Any
from base import BaseElement


@dataclass
class IfsPoint(BaseElement):
    Name: str
    MonType: str = "0"
    ConType: str = "0"
    MonAddrDecimal: str = ""
    ConAddrDecimal: str = ""
    OldName: Optional[str] = None


@dataclass
class Link_IfsPointLinksToInfo(BaseElement):
    PathB: str


def convertir_a_entero(s: Optional[Any], valor_defecto: int = 0) -> int:
    if s is None:
        return valor_defecto
    try:
        return int(float(str(s).strip()))
    except (ValueError, TypeError):
        return valor_defecto


def map_signal(signal_type: str, code: int, protocolo: str) -> str:
    if str(code) == "0":
        return "0"

    mapping: Dict[str, Dict[str, Dict[int, str]]] = {
        "DNP": {
            "mon_type_map": {1: "1", 30: "9"},
            "con_type_map": {10: "45", 40: "65"},
        },
        "104": {
            "mon_type_map": {30: "30", 36: "36"},
            "con_type_map": {45: "45", 50: "50", 46: "46"},
        },
    }

    try:
        prot_map = mapping.get(str(protocolo))
        if not prot_map:
            raise KeyError(f"Protocolo {protocolo} desconocido")
        return prot_map[signal_type][code]
    except (KeyError, TypeError):
        # print(f"Warning: Mapeo no encontrado para {protocolo}/{signal_type}/{code}")
        return "0"


def create_ifs(ifs_dic: Dict[str, Any]) -> ET.Element:
    proto = str(ifs_dic.get("PROTOCOLO", ""))

    mon_val = convertir_a_entero(ifs_dic.get("MonType"))
    con_val = convertir_a_entero(ifs_dic.get("ConType"))

    mon_type = map_signal("mon_type_map", mon_val, proto)
    con_type = map_signal("con_type_map", con_val, proto)

    point_type = str(ifs_dic.get("PointType", ""))
    mon_addr = convertir_a_entero(ifs_dic.get("MonAddrDecimal"))
    con_addr = convertir_a_entero(ifs_dic.get("ConAddrDecimal"))

    # Lógica de nombre
    if ifs_dic.get("NEW_IFS_NAME"):
        name = str(ifs_dic.get("NEW_IFS_NAME"))
        old_name = str(ifs_dic.get("OLD_IFS_NAME")) if ifs_dic.get("OLD_IFS_NAME") else None
    else:
        suffix = ""
        if mon_addr:
            suffix += "M"
        if con_addr:
            suffix += "C"
        path_clean = str(ifs_dic.get("path", "")).replace(":", "_")
        name = f"{path_clean}_{point_type}_{suffix}"
        old_name = None

    ifs = IfsPoint(Name=name, MonType=mon_type, ConType=con_type, MonAddrDecimal=str(mon_addr), ConAddrDecimal=str(con_addr), OldName=old_name)

    imm_path = ifs_dic.get("IMM_Path", "")
    raw_path = str(ifs_dic.get("path", "")).replace(":", "/")
    path_link = f"{imm_path}/{raw_path}/{point_type}"

    xml_elem = ifs.to_xml_element()
    xml_elem.append(Link_IfsPointLinksToInfo(PathB=path_link).to_xml_element())

    return xml_elem
