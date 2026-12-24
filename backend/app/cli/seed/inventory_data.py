"""The synthetic product catalogue (P6-04). Every maker, model, and value is made up for the demo.
The barcodes start with 2, which GS1 keeps for use inside a shop, so none is a real product's."""

from dataclasses import dataclass, field
from typing import Final

from app.modules.inventory.enums import ProductKind, Tracking

type Value = str | int | bool

# (code, English name, Arabic name)
MANUFACTURERS: Final = (
    ("SYN-INSTR", "Synthetic Instruments", "الأجهزة التجريبية"),
    ("SYN-DRIVES", "Synthetic Drives", "المغيرات التجريبية"),
)
INSTRUMENTS: Final = MANUFACTURERS[0][0]
DRIVES: Final = MANUFACTURERS[1][0]

# (code, the code of the category above it, English name, Arabic name)
CATEGORIES: Final = (
    ("SYN-LEVEL", "SENSOR", "Synthetic level sensors", "حساسات مستوى تجريبية"),
    ("SYN-CABLE", "ELECTRICAL", "Synthetic cables", "كابلات تجريبية"),
)


@dataclass(frozen=True)
class Item:
    """A product. `category` and `unit` are codes, of the seed's or of those that every
    organization starts with."""

    name_en: str
    name_ar: str
    category: str
    unit: str
    kind: ProductKind = ProductKind.EQUIPMENT
    tracking: Tracking = Tracking.NONE
    maker: str | None = None
    model: str | None = None
    barcode: str | None = None
    # Each label in English and in Arabic, its value, and what a number is measured in.
    specifications: tuple[tuple[str, str, Value, str | None], ...] = field(default=())


ITEMS: Final = (
    Item(
        "Synthetic compact PLC",
        "وحدة تحكم منطقية مدمجة تجريبية",
        "PLC",
        "PCS",
        tracking=Tracking.SERIAL,
        maker=INSTRUMENTS,
        model="SYN-PLC-14",
        barcode="2000000000015",
        specifications=(
            ("Digital inputs", "مداخل رقمية", 14, None),
            ("Supply", "التغذية", 24, "V"),
            ("Ethernet port", "منفذ إيثرنت", True, None),
        ),
    ),
    Item(
        "Synthetic pressure transmitter",
        "جهاز إرسال ضغط تجريبي",
        "PRESSURE",
        "PCS",
        tracking=Tracking.SERIAL,
        maker=INSTRUMENTS,
        model="SYN-PT-16",
        barcode="2000000000022",
        specifications=(
            ("Range", "المدى", 16, "bar"),
            ("Lowest temperature", "أدنى حرارة", -20, "°C"),
            ("Output", "الخرج", "4-20 mA", None),
        ),
    ),
    Item(
        "Synthetic ultrasonic level sensor",
        "حساس مستوى بالموجات فوق الصوتية تجريبي",
        "SYN-LEVEL",
        "PCS",
        tracking=Tracking.SERIAL,
        maker=INSTRUMENTS,
        model="SYN-LS-08",
        barcode="2000000000039",
        specifications=(("Range", "المدى", 8, "m"),),
    ),
    Item(
        "Synthetic electromagnetic flow meter",
        "جهاز قياس تدفق كهرومغناطيسي تجريبي",
        "FLOW",
        "PCS",
        tracking=Tracking.SERIAL,
        maker=INSTRUMENTS,
        model="SYN-FM-100",
        barcode="2000000000046",
        specifications=(("Pipe size", "قطر الأنبوب", 100, "mm"),),
    ),
    Item(
        "Synthetic variable frequency drive",
        "مغير تردد تجريبي",
        "VFD",
        "PCS",
        tracking=Tracking.SERIAL,
        maker=DRIVES,
        model="SYN-VFD-11",
        barcode="2000000000053",
        specifications=(("Power", "القدرة", 11, "kW"),),
    ),
    Item(
        "Synthetic drive cooling fan",
        "مروحة تبريد لمغير التردد تجريبية",
        "SPARE",
        "PCS",
        kind=ProductKind.SPARE_PART,
        maker=DRIVES,
        model="SYN-FAN-11",
        barcode="2000000000060",
    ),
    Item(
        "Synthetic signal cable",
        "كابل إشارة تجريبي",
        "SYN-CABLE",
        "M",
        kind=ProductKind.CONSUMABLE,
        barcode="2000000000077",
        specifications=(("Shielded", "معزول", True, None),),
    ),
    Item(
        "Synthetic contact cleaner",
        "منظف ملامسات تجريبي",
        "ELECTRICAL",
        "PCS",
        kind=ProductKind.CONSUMABLE,
        tracking=Tracking.LOT,
        barcode="2000000000084",
    ),
    Item(
        "Synthetic commissioning visit",
        "زيارة تشغيل تجريبية",
        "PANEL",
        "DAY",
        kind=ProductKind.SERVICE,
    ),
)
