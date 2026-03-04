from dataclasses import dataclass
from datetime import date
from abc import ABC, abstractmethod


@dataclass
class AbstractEvent(ABC):
    """
    Abstrakte Oberklasse für verschiedene Terminarten.[file:58]
    """
    datum: date
    titel: str
    status: str  # z.B. "Geplant", "Erledigt", "In Bearbeitung"

    @abstractmethod
    def event_typ(self) -> str:
        """
        Muss in Unterklassen überschrieben werden und den Typ liefern.[file:58]
        """
        raise NotImplementedError


@dataclass
class ModulTermin(AbstractEvent):
    """
    Termin im Kontext eines Moduls (Vorlesung, Prüfung, Abgabe).[file:58]
    """
    modulcode: str
    kategorie: str  # "Vorlesung", "Prüfung", "Abgabe"

    def event_typ(self) -> str:
        return self.kategorie
