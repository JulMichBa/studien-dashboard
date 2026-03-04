from dataclasses import dataclass, field
from typing import Optional
from .studium_plan import StudiumPlan


@dataclass
class StudentIn:
    matrikelnummer: str
    name: str
    email: str
    studiengang: str
    zeitmodell: str
    start_semester: str
    studium_plan: Optional[StudiumPlan] = field(default=None)

    def set_studium_plan(self, plan: StudiumPlan) -> None:
        self.studium_plan = plan

    def getAktuellerFortschritt(self) -> float:
        if self.studium_plan:
            return self.studium_plan.fortschritt_prozent()
        return 0.0