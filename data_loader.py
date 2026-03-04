import pandas as pd

from domain.studium_plan import StudiumPlan
from domain.modul import Modul, ModulStatus


def _txt(x) -> str:
    return "" if pd.isna(x) else str(x).strip()


def _is_bitte_waehlen(kursname: str) -> bool:
    t = kursname.lower()
    return "bitte" in t and ("wähl" in t or "wahl" in t)


def _semester_for(row, zeitmodell: str) -> str:
    if zeitmodell == "Vollzeit":
        sem = row.get("Semester_VZ")
    elif zeitmodell == "Teilzeit 1":
        sem = row.get("Semester_TZ1")
    else:
        sem = row.get("Semester_TZ2")
    sem = _txt(sem)
    return sem if sem else "Unbekannt"


def lade_studienplan_aus_csv(pfad: str, gesamt_ects: int, zeitmodell: str) -> StudiumPlan:
    """
    CSV-Spalten (dein Screenshot):
    Semester_VZ | Semester_TZ1 | Semester_TZ2 | Modul | Kurscode | Kursname | ECTS-Punkte
    """

    df = pd.read_csv(pfad, sep=";", encoding="latin1")

    plan = StudiumPlan(name="Studienplan", gesamt_ects=gesamt_ects)

    # Wahlpflicht-Katalog: Bereich -> Liste Optionen (titel, ects)
    wpm_katalog = {"A": [], "B": [], "C": [], "D": []}
    slot_counter = {"A": 0, "B": 0, "C": 0, "D": 0}

    current_wpm_bereich = None

    for _, row in df.iterrows():
        modul_spalte = _txt(row.get("Modul"))
        kurscode = _txt(row.get("Kurscode"))
        kursname = _txt(row.get("Kursname"))
        ects_raw = row.get("ECTS-Punkte", 0)

        # ECTS robust parsen
        try:
            ects = int(ects_raw) if pd.notna(ects_raw) else 0
        except Exception:
            ects = 0

    # ---------------------------------------------
    # 1) Erkennen, ob wir in einen Wahlpflichtbereich "einsteigen"
    # ---------------------------------------------
        if modul_spalte.upper().startswith("WAHLPFLICHTBEREICH"):
            current_wpm_bereich = modul_spalte.split()[-1].strip().upper()  # A/B/C/D
        elif modul_spalte:  
        # wenn Modul-Spalte NICHT leer ist und KEIN Wahlpflichtbereich -> wir verlassen ggf. Block
            current_wpm_bereich = None

    # ---------------------------------------------
    # 2) Wenn wir in einem Wahlpflichtbereich sind:
    #    - "Bitte wählen..." = Slot-Modul in Plan
    #    - sonst = Option in Katalog
    # ---------------------------------------------
        if current_wpm_bereich in {"A", "B", "C", "D"}:
            bereich = current_wpm_bereich

        # Slot-Zeile (Bitte wählen…)
            if _is_bitte_waehlen(kursname):
                sem = _semester_for(row, zeitmodell)

                slot_counter[bereich] += 1
                slot_code = f"WPM_SLOT_{bereich}_{slot_counter[bereich]}"

                slot = Modul(
                    modulcode=slot_code,
                    titel=f"Wahlpflichtbereich {bereich}: Bitte wählen…",
                    ects=ects if ects > 0 else 5,
                    semester=sem,
                    status=ModulStatus.GEPLANT,
                )
                slot.is_wahlpflicht_slot = True
                slot.wahlpflicht_bereich = bereich

                plan.add_modul(slot)
                continue

            # Optionszeile (Kursname vorhanden, ECTS > 0)
            if kursname and ects > 0:
                wpm_katalog[bereich].append({"titel": kursname, "ects": ects})
                continue

            # sonst (leere Zeilen im Block) ignorieren
            continue

    # ---------------------------------------------
    # 3) Normale Module (Pflicht etc.)
    # ---------------------------------------------
        if not kurscode:
            continue

        # Platzhalter "Bitte wählen..." außerhalb WPM überspringen
        if _is_bitte_waehlen(kursname):
            continue

        sem = _semester_for(row, zeitmodell)

        modul = Modul(
            modulcode=kurscode,
            titel=kursname,
            ects=ects,
            semester=sem,
            status=ModulStatus.GEPLANT,
        )
        plan.add_modul(modul)

    # Katalog am Plan “anhängen”
    plan.wpm_katalog = wpm_katalog
    return plan