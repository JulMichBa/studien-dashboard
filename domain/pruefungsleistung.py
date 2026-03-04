from dataclasses import dataclass
from typing import Optional


@dataclass
class Pruefungsleistung:
    bezeichnung: str
    note: Optional[float]
    bestanden: bool
    versuch: int

def ist_bestanden(self):
    return self.note is not None and self.note <= 4.0