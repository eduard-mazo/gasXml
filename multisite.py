import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict


@dataclass
class BaseElement:
    def to_xml_element(self):
        tag_name = self.__class__.__name__
        attributes = {
            key: str(value) for key, value in asdict(self).items() if value is not None
        }
        return ET.Element(tag_name, attributes)


@dataclass
class ControlCenterDataAccessRight(BaseElement):
    MasterPriority: str = None
    Name: str = None
    IsAvailable: str = "true"
    ControlPermission: str = None


@dataclass
class Link_ControlCenterDataAccessRightAssignedToMultisiteControlCenter(BaseElement):
    PathB: str = None


def create_multisite(multisite_num):
    multisite = ControlCenterDataAccessRight(
        MasterPriority=multisite_num,
        Name=f".P{multisite_num}",
        ControlPermission=multisite_num,
    )
    multisite_link = Link_ControlCenterDataAccessRightAssignedToMultisiteControlCenter(
        PathB=f".EPM-MultisiteDefinition/.MultisiteControlCenters/{multisite_num}-P{multisite_num}"
    )

    multisite_xml = multisite.to_xml_element()
    multisite_link_xml = multisite_link.to_xml_element()

    multisite_xml.append(multisite_link_xml)

    return multisite_xml


# ------------------------------------------------------------
