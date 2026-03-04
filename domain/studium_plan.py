from dataclasses import dataclass, field
from typing import List, Dict
from .modul import Modul


@dataclass
class StudiumPlan:
    name: str
    gesamt_ects: int
    module: List[Modul] = field(default_factory=list)

    def add_modul(self, modul: Modul) -> None:
        self.module.append(modul)

    def bestandene_ects(self) -> int:
        return sum(m.ects for m in self.module if m.ist_bestanden())

    def fortschritt_prozent(self) -> float:
        if self.gesamt_ects == 0:
            return 0.0
        return self.bestandene_ects() / self.gesamt_ects * 100

    def module_nach_semester(self) -> Dict[str, List[Modul]]:
        semester_dict = {}
        for modul in self.module:
            semester_dict.setdefault(modul.semester, []).append(modul)
        return semester_dict

    def abgeschlossene_semester(self) -> List[str]:
        abgeschlossen = []
        for sem, module in self.module_nach_semester().items():
            if all(m.ist_bestanden() for m in module):
                abgeschlossen.append(sem)
        return abgeschlossen