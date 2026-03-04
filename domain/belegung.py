from dataclasses import dataclass
from enum import Enum

from .student import StudentIn
from .modul import Modul


class BelegungsStatus(Enum):
    """
    Mögliche Statuswerte für eine Belegung (Enum).[file:58]
    """
    GEPLANT = "Geplant"
    BELEGT = "Belegt"
    ABGESCHLOSSEN = "Abgeschlossen"


@dataclass
class Belegung:
    """
    Assoziationsklasse zwischen StudentIn und Modul.[file:58]
    """
    student: StudentIn
    modul: Modul
    status: BelegungsStatus
