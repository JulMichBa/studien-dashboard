from dataclasses import dataclass, field
from typing import List
from enum import Enum
from .pruefungsleistung import Pruefungsleistung


class ModulStatus(Enum):
    GEPLANT = "geplant"
    LAUFEND = "laufend"
    ABGESCHLOSSEN = "abgeschlossen"


@dataclass
class Modul:
    modulcode: str
    titel: str
    ects: int
    semester: str
    status: ModulStatus = ModulStatus.GEPLANT
    pruefungsleistungen: List[Pruefungsleistung] = field(default_factory=list)

    def ist_bestanden(self) -> bool:
        return self.status == ModulStatus.ABGESCHLOSSEN
    
    def getModule(self):
        return self.module