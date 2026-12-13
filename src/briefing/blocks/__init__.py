"""briefing.blocks — core block types re-exported from one place.

Custom-visualisation blocks (DataProfile, DataDive) live in ``briefing.lab``.
"""
from briefing.blocks.asset import DataTable, Plot, Table
from briefing.blocks.banner import Banner
from briefing.blocks.base import Block, BlockId, BlockOrPrimitive, ContainerBlock, wrap_block
from briefing.blocks.chips import Chip, Chips
from briefing.blocks.diagrams import Steps, Timeline
from briefing.blocks.files import Attachment, Image
from briefing.blocks.header import Header
from briefing.blocks.layout import Briefing, Card, Group, Page, Select, SelectType, TabStyle, Toggle, VAlign
from briefing.blocks.text import HTML, Alert, AlertLevel, BigNumber, Code, Formula, Text

__all__: list[str] = [
    # base
    "Block",
    "BlockId",
    "BlockOrPrimitive",
    "ContainerBlock",
    "wrap_block",
    # text
    "Alert",
    "AlertLevel",
    "BigNumber",
    "Card",
    "Chip",
    "Chips",
    "Code",
    "Formula",
    "HTML",
    "Text",
    # layout
    "Briefing",
    "Group",
    "Header",
    "Page",
    "Select",
    "SelectType",
    "TabStyle",
    "Toggle",
    "VAlign",
    # asset
    "Attachment",
    "Banner",
    "Image",
    "DataTable",
    "Plot",
    "Table",
    # drawings (#273)
    "Steps",
    "Timeline",
]
