import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, Any, Optional
from base import BaseElement


@dataclass
class Block(BaseElement):
    ODBName: Optional[str] = None
    BlockType: Optional[str] = None
    Name: Optional[str] = None
    AreaOfResponsibilityId: Optional[str] = None
    LogbookText: Optional[str] = None
    blockName: Optional[str] = None  # Este campo define el nombre del tag XML


def create_block(bloque: Dict[str, Any]) -> ET.Element:
    block = Block(
        ODBName=str(bloque.get("ODBName")),
        BlockType=str(bloque.get("BlockType")),
        Name=str(bloque.get("ODBName")),
        AreaOfResponsibilityId=str(bloque.get("AreaOfResponsibilityId")),
        LogbookText=str(bloque.get("ODBName")),
        blockName=str(bloque.get("blockName")),
    )
    return block.to_xml_element()
