import streamlit as st
import calendar
import base64

from datetime import datetime, date, time, timedelta
from domain.student import StudentIn
from domain.pruefungsleistung import Pruefungsleistung
from domain.modul import ModulStatus
from data_loader import lade_studienplan_aus_csv
from storage_json import save_state, load_state


# ---------------------------------------------------
# Demo-Daten
# ---------------------------------------------------
def erzeuge_demo_daten() -> StudentIn:
    student = StudentIn(
        matrikelnummer="IU14144202",
        name="Julia Michael",
        email="julia.michael1@iu-study.org",
        studiengang="Angewandte Künstliche Intelligenz",
        zeitmodell="Vollzeit",
        start_semester="2025-09",
    )

    plan = lade_studienplan_aus_csv(
        "data/Studienplan.csv",
        gesamt_ects=180,
        zeitmodell=student.zeitmodell,
    )
    student.set_studium_plan(plan)
    return student

# ---------------------------------------------------
# Session State Init (WICHTIG)
# ---------------------------------------------------
def init_state() -> None:
    if "student" not in st.session_state:
        loaded = load_state()
        if loaded and "student" in loaded:
            s = loaded["student"]
            student = StudentIn(
                matrikelnummer=s.get("matrikelnummer", ""),
                name=s.get("name", ""),
                email=s.get("email", ""),
                studiengang=s.get("studiengang", ""),
                zeitmodell=s.get("zeitmodell", "Vollzeit"),
                start_semester=s.get("start_semester", "2025-09"),
            )
            plan = lade_studienplan_aus_csv("data/Studienplan.csv", 180, student.zeitmodell)
            student.set_studium_plan(plan)
            st.session_state.student = student

            st.session_state.termine = loaded.get("termine", [])
            st.session_state.todos = loaded.get("todos", [])
            st.session_state.wahlpflicht = loaded.get("wahlpflicht", {})
            st.session_state.avatar_b64 = loaded.get("avatar_b64", None)
        else:
            st.session_state.student = erzeuge_demo_daten()

    # Restliche Keys IMMER setzen, falls sie fehlen
    if "termine" not in st.session_state:
        st.session_state.termine = []
    if "todos" not in st.session_state:
        st.session_state.todos = []
    if "wahlpflicht" not in st.session_state:
        st.session_state.wahlpflicht = {}
    if "avatar_b64" not in st.session_state:
        st.session_state.avatar_b64 = None
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    if "outlook_url" not in st.session_state:
        st.session_state.outlook_url = ""
    if "teams_url" not in st.session_state:
        st.session_state.teams_url = ""

def persist_state() -> None:
    save_state(
        student=st.session_state.student,
        termine=st.session_state.termine,
        todos=st.session_state.todos,
        wahlpflicht=st.session_state.wahlpflicht,
        avatar_b64=st.session_state.avatar_b64,
    )

# ---------------------------------------------------
# Views
# ---------------------------------------------------
def zeige_dashboard(student: StudentIn) -> None:
    plan = student.studium_plan

    left, center, right = st.columns([1.2, 5, 1.5])

    with left:
        if st.session_state.avatar_b64:
            st.markdown(
                f"""
                <img src="data:image/png;base64,{st.session_state.avatar_b64}"
                     style="width:110px;height:110px;border-radius:55px;border:3px solid #333;">
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div style="width:110px;height:110px;border-radius:55px;border:3px solid #333;
                            display:flex;align-items:center;justify-content:center;font-size:42px;">
                  🙂
                </div>
                """,
                unsafe_allow_html=True,
            )

    with center:
        st.markdown(f"**{student.name}**")
        st.caption(f"{student.studiengang} · {student.zeitmodell} · {student.matrikelnummer}")
        progress = plan.fortschritt_prozent()
        st.progress(int(progress))  # OHNE Prozent-Text darunter

    abgeschlossen = plan.abgeschlossene_semester()
    if abgeschlossen:
        st.subheader("Abgeschlossene Semester")
        for sem in abgeschlossen:
            st.success(f"{sem} abgeschlossen ✔")

    with right:
        ects = plan.bestandene_ects()
        avg = berechne_durchschnittsnote(student)
        avg_text = f"{avg:.2f}" if avg is not None else "—"

        st.markdown(
            f"""
            <div style="width:120px;height:120px;border-radius:60px;border:3px solid #333;
                        display:flex;flex-direction:column;align-items:center;justify-content:center;
                        font-size:14px;text-align:center;line-height:1.2;">
              <div style="font-weight:bold;">ECTS</div>
              <div style="margin-bottom:6px;">{ects} / {plan.gesamt_ects}</div>
              <div style="font-weight:bold;">Ø-Note</div>
              <div>{avg_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("---")

 # --- 2x2 Layout: links breiter ---
    colL, colR = st.columns([1.6, 1])

    # Obere Reihe
    with colL:
        zeige_laufende_module_kompakt(student)

    with colR:
        zeige_todos()

    st.write("")

    # Untere Reihe
    colL2, colR2 = st.columns([1.6, 1])

    with colL2:
        # Wochenplan beibehalten
        zeige_wochenplan()

    with colR2:
        st.markdown("#### Die nächsten Termine")

        heute = date.today()
        limit = heute + timedelta(days=14)

        def termin_in_14_tagen(t):
            try:
                d = date.fromisoformat(t["datum"])
                return heute <= d <= limit
            except Exception:
                return False

        termine_14 = [t for t in st.session_state.termine if termin_in_14_tagen(t)]
        termine_14_sorted = sorted(termine_14, key=lambda t: (t["datum"], t["start"]))
        kommende = termine_14_sorted[:8]

        if not kommende:
            st.info("Keine Termine in den nächsten 14 Tagen.")
        else:
            for t in kommende:
                st.write(f"{t['datum']} · {t['start']}–{t['ende']} · {t['titel']} ({t['typ']})")

def zeige_einstellungen(student: StudentIn) -> None:
    st.header("Profil & Einstellungen")

    colA, colB = st.columns([1, 2])

    with colA:
        if st.session_state.avatar_b64:
            st.markdown(
                f"""
                <img src="data:image/png;base64,{st.session_state.avatar_b64}"
                     style="width:120px;height:120px;border-radius:60px;border:3px solid #333;">
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div style="width:120px;height:120px;border-radius:60px;border:3px solid #333;
                            display:flex;align-items:center;justify-content:center;font-size:48px;">
                  🙂
                </div>
                """,
                unsafe_allow_html=True,
            )

        avatar = st.file_uploader("Avatar hochladen (optional)", type=["png", "jpg", "jpeg"])
        if avatar is not None:
            st.session_state.avatar_b64 = base64.b64encode(avatar.read()).decode("utf-8")
            st.success("Avatar geladen.")

        if st.button("Avatar entfernen"):
            st.session_state.avatar_b64 = None
            persist_state()
            st.rerun()

    with colB:
        with st.form("profil_form"):
            neuer_name = st.text_input("Name", value=student.name)
            neue_email = st.text_input("E-Mail", value=student.email)
            neuer_studiengang = st.text_input("Studiengang", value=student.studiengang)

            zeitmodelle = ["Vollzeit", "Teilzeit 1", "Teilzeit 2"]
            zeitmodell_neu = st.selectbox(
                "Zeitmodell",
                zeitmodelle,
                index=zeitmodelle.index(student.zeitmodell) if student.zeitmodell in zeitmodelle else 0,
            )

            speichern = st.form_submit_button("Speichern")

        if speichern:
            student.name = neuer_name
            student.email = neue_email
            student.studiengang = neuer_studiengang

            # Wenn Zeitmodell geändert → Studienplan neu laden
            if zeitmodell_neu != student.zeitmodell:
                student.zeitmodell = zeitmodell_neu
                plan = lade_studienplan_aus_csv("data/Studienplan.csv", 180, student.zeitmodell)
                student.set_studium_plan(plan)

            persist_state()
            st.success("Profil gespeichert.")
            st.rerun()

    st.markdown("---")
    st.subheader("Integrationen (optional)")

    outlook_url = st.text_input(
        "Outlook-Link (z.B. Kalender oder Webmail)",
        value=st.session_state.get("outlook_url", "")
    )
    teams_url = st.text_input(
        "Teams-Link (Team/Channel/Meeting URL)",
        value=st.session_state.get("teams_url", "")
    )

    # Werte in Session übernehmen
    st.session_state.outlook_url = outlook_url.strip()
    st.session_state.teams_url = teams_url.strip()


def zeige_wochenplan() -> None:
    st.subheader("Wochenplan (08:00–20:00)")

    heute = date.today()
    monday = heute - timedelta(days=heute.weekday())
    week_start = st.date_input("Woche ab (Montag)", value=monday)
    week_start = week_start - timedelta(days=week_start.weekday())

    tage = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

    with st.expander("➕ Termin hinzufügen", expanded=False):
        colA, colB, colC = st.columns(3)

        with colA:
            day_idx = st.selectbox("Tag", list(range(7)), format_func=lambda i: tage[i])
            start_t = st.time_input("Start", value=time(8, 0))
        with colB:
            end_t = st.time_input("Ende", value=time(9, 0))
            typ = st.selectbox("Typ", ["Vorlesung", "Lernen", "Prüfung", "Abgabe", "Sonstiges"])
        with colC:
            titel = st.text_input("Titel")
            ort = st.text_input("Ort (optional)", value="")

        if st.button("Termin speichern"):
            if not titel.strip():
                st.warning("Bitte Titel eingeben.")
            elif datetime.combine(date.today(), end_t) <= datetime.combine(date.today(), start_t):
                st.warning("Ende muss nach Start liegen.")
            else:
                termin_date = (week_start + timedelta(days=int(day_idx))).isoformat()
                st.session_state.termine.append(
                    {
                        "datum": termin_date,
                        "start": start_t.strftime("%H:%M"),
                        "ende": end_t.strftime("%H:%M"),
                        "titel": titel.strip(),
                        "typ": typ,
                        "ort": ort.strip(),
                    }
                )
                persist_state()
                st.success("Termin gespeichert.")
                st.rerun()

    # Raster anzeigen
    start_hour, end_hour = 8, 20
    week_dates = [(week_start + timedelta(days=i)).isoformat() for i in range(7)]
    week_termine = [t for t in st.session_state.termine if t.get("datum") in set(week_dates)]

    # Kopfzeile
    head_cols = st.columns([1] + [1] * 7)
    with head_cols[0]:
        st.markdown("**Zeit**")
    for i in range(7):
        d = week_start + timedelta(days=i)
        with head_cols[i + 1]:
            st.markdown(f"**{tage[i]}**<br/>{d.strftime('%d.%m')}", unsafe_allow_html=True)

    for h in range(start_hour, end_hour):
        row_cols = st.columns([1] + [1] * 7)
        with row_cols[0]:
            st.markdown(f"{h:02d}:00")

        for i in range(7):
            d = week_dates[i]
            slot = []
            for t in week_termine:
                if t["datum"] != d:
                    continue
                sh = int(t["start"].split(":")[0])
                eh = int(t["ende"].split(":")[0])
                if sh <= h < eh:
                    slot.append(t)

            with row_cols[i + 1]:
                if slot:
                    for idx, t in enumerate(slot[:2]):
                        st.markdown(f"**{t['titel']}**  \n{t['start']}–{t['ende']} · {t['typ']}")
                        if st.button("🗑️", key=f"del_{d}_{h}_{i}_{idx}_{t['titel']}"):
                            st.session_state.termine.remove(t)
                            persist_state()
                            st.rerun()
                    if len(slot) > 2:
                        st.caption(f"+{len(slot) - 2} weitere")
                else:
                    st.caption(" ")

def berechne_durchschnittsnote(student: StudentIn) -> float | None:
    plan = student.studium_plan
    noten = []
    for m in plan.module:
        for pl in m.pruefungsleistungen:
            if pl.note is not None:
                noten.append(pl.note)
    if not noten:
        return None
    return sum(noten) / len(noten)


def zeige_todos():
    st.markdown("#### Offene Punkte")

    # Eingabe über Form -> vermeidet SessionState-Ärger
    with st.form("todo_form", clear_on_submit=True):
        neuer_text = st.text_input("Neues To-Do", placeholder="To-Do hinzufügen…")
        submitted = st.form_submit_button("＋ Hinzufügen")

    if submitted:
        if neuer_text.strip():
            st.session_state.todos.append({"text": neuer_text.strip(), "done": False})
            persist_state()
            st.rerun()
        else:
            st.warning("Bitte Text eingeben.")

    # Liste
    if not st.session_state.todos:
        st.info("Noch keine offenen Punkte.")
        return

    for i, todo in enumerate(st.session_state.todos):
        c1, c2, c3 = st.columns([0.6, 4, 1])

        with c1:
            done = st.checkbox("", value=todo["done"], key=f"todo_done_{i}")
        with c2:
            st.write(todo["text"])
        with c3:
            if st.button("🗑️", key=f"todo_del_{i}"):
                st.session_state.todos.pop(i)
                persist_state()
                st.rerun()

        # Checkbox-Änderung speichern
        if done != todo["done"]:
            st.session_state.todos[i]["done"] = done
            persist_state()
            st.rerun()

def zeige_laufende_module_kompakt(student: StudentIn):
    st.markdown("#### Laufende Module")

    plan = student.studium_plan
    laufend = [m for m in plan.module if m.status == ModulStatus.LAUFEND]

    if not laufend:
        st.info("Keine laufenden Module. Starte Module im Studienplan.")
        return

    for m in laufend:
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])

            with c1:
                st.write(f"**{m.titel}**")
                st.caption(f"{m.modulcode} · {m.semester} · {m.ects} ECTS")

            with c2:
                with st.expander("Abschließen", expanded=False):
                    note = st.number_input(
                        "Note",
                        min_value=1.0,
                        max_value=5.0,
                        value=1.0,
                        step=0.1,
                        key=f"dash_note_{m.modulcode}",
                    )
                    versuch = st.number_input(
                        "Versuch",
                        min_value=1,
                        max_value=3,
                        value=1,
                        step=1,
                        key=f"dash_try_{m.modulcode}",
                    )

                    if st.button("Modul abschließen", key=f"dash_finish_{m.modulcode}"):
                        pl = Pruefungsleistung(
                            bezeichnung="Modulprüfung",
                            note=note,
                            bestanden=note <= 4.0,
                            versuch=versuch,
                        )
                        m.pruefungsleistungen.append(pl)
                        m.status = ModulStatus.ABGESCHLOSSEN
                        persist_state()
                        st.success("Abgeschlossen ✅")
                        st.rerun()


def zeige_studienplan(student: StudentIn) -> None:
    plan = student.studium_plan
    semester_dict = plan.module_nach_semester()

    for sem in sorted(semester_dict.keys()):
        st.subheader(sem)

        for modul in semester_dict[sem]:
            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(f"**{modul.titel}**")

                # Wahlpflicht-Slot Auswahl (wenn vorhanden)
                if getattr(modul, "is_wahlpflicht_slot", False):
                    bereich = getattr(modul, "wahlpflicht_bereich", None)
                    katalog = getattr(plan, "wpm_katalog", {})
                    optionen = katalog.get(bereich, [])

                    if not optionen:
                        st.error(f"Keine Wahlpflicht-Optionen für Bereich {bereich} gefunden (CSV prüfen).")
                    else:
                        labels = [o["titel"] for o in optionen]
                        key_state = f"WPM_{bereich}"

                        default_idx = 0
                        if key_state in st.session_state.wahlpflicht:
                            chosen_title = st.session_state.wahlpflicht[key_state].get("titel")
                            if chosen_title in labels:
                                default_idx = labels.index(chosen_title)

                        chosen = st.selectbox(
                            f"Wahlpflichtbereich {bereich} auswählen",
                            labels,
                            index=default_idx,
                            key=f"select_{bereich}_{modul.modulcode}",
                        )

                        chosen_obj = next(o for o in optionen if o["titel"] == chosen)

                        modul.titel = f"Wahlpflichtbereich {bereich}: {chosen_obj['titel']}"
                        modul.ects = int(chosen_obj["ects"])
                        st.session_state.wahlpflicht[key_state] = {"titel": chosen_obj["titel"], "ects": int(chosen_obj["ects"])}

                st.write(f"ECTS: {modul.ects}")
                st.write(f"Status: {modul.status.value}")

            with col2:
                if modul.status == ModulStatus.GEPLANT:
                    if st.button("Starten", key=f"start_{modul.modulcode}"):
                        modul.status = ModulStatus.LAUFEND
                        persist_state()
                        st.rerun()

                elif modul.status == ModulStatus.LAUFEND:
                    note = st.number_input("Note", 1.0, 5.0, 1.0, key=f"note_{modul.modulcode}")
                    versuch = st.number_input("Versuch", 1, 3, 1, key=f"versuch_{modul.modulcode}")

                    if st.button("Abschließen", key=f"finish_{modul.modulcode}"):
                        pl = Pruefungsleistung(
                            bezeichnung="Modulprüfung",
                            note=note,
                            bestanden=note <= 4.0,
                            versuch=versuch,
                        )
                        modul.pruefungsleistungen.append(pl)
                        modul.status = ModulStatus.ABGESCHLOSSEN
                        persist_state()
                        st.rerun()
                else:
                    st.success("✔ Abgeschlossen")

def zeige_monatskalender() -> None:
    st.header("Kalender (Monat)")

    # Monat/Jahr in Session halten
    if "cal_year" not in st.session_state:
        today = date.today()
        st.session_state.cal_year = today.year
        st.session_state.cal_month = today.month

    colL, colM, colR = st.columns([1, 2, 1])
    with colL:
        if st.button("◀ Vorheriger Monat"):
            st.session_state.cal_month -= 1
            if st.session_state.cal_month == 0:
                st.session_state.cal_month = 12
                st.session_state.cal_year -= 1
            st.rerun()

    with colM:
        st.subheader(f"{calendar.month_name[st.session_state.cal_month]} {st.session_state.cal_year}")

    with colR:
        if st.button("Nächster Monat ▶"):
            st.session_state.cal_month += 1
            if st.session_state.cal_month == 13:
                st.session_state.cal_month = 1
                st.session_state.cal_year += 1
            st.rerun()

    year = st.session_state.cal_year
    month = st.session_state.cal_month
    month_matrix = calendar.monthcalendar(year, month)

    # Termine nach Datum bündeln
    termin_map = {}
    for t in st.session_state.termine:
        termin_map.setdefault(t["datum"], []).append(t)

    # Kalender anzeigen
    tage_header = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    header_cols = st.columns(7)
    for i, h in enumerate(tage_header):
        with header_cols[i]:
            st.markdown(f"**{h}**")

    for week in month_matrix:
        cols = st.columns(7)
        for i, day_num in enumerate(week):
            with cols[i]:
                if day_num == 0:
                    st.caption(" ")
                else:
                    d = date(year, month, day_num).isoformat()

                    st.markdown(f"**{day_num}**", help=d)

                    # Kurzübersicht: max 2 Termine
                    if d in termin_map:
                        for t in sorted(termin_map[d], key=lambda x: x["start"])[:2]:
                            st.caption(f"{t['start']} {t['titel']}")
                        if len(termin_map[d]) > 2:
                            st.caption(f"+{len(termin_map[d]) - 2} weitere")

                    # Quick add Button pro Tag
                    if st.button("＋", key=f"quickadd_{d}"):
                        st.session_state.quick_add_date = d
                        st.rerun()

    # Quick add Formular (unter Kalender)
    if "quick_add_date" in st.session_state:
        d = st.session_state.quick_add_date
        st.markdown("---")
        st.subheader(f"Termin hinzufügen am {d}")

        with st.form("quick_add_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                start_t = st.time_input("Start", value=time(8, 0), key="qa_start")
            with c2:
                end_t = st.time_input("Ende", value=time(9, 0), key="qa_end")
            with c3:
                typ = st.selectbox("Typ", ["Vorlesung", "Lernen", "Prüfung", "Abgabe", "Sonstiges"], key="qa_typ")

            titel = st.text_input("Titel", key="qa_title")
            ort = st.text_input("Ort (optional)", key="qa_ort")

            speichern = st.form_submit_button("Speichern")
            abbrechen = st.form_submit_button("Abbrechen")

        if abbrechen:
            del st.session_state.quick_add_date
            st.rerun()

        if speichern:
            if not titel.strip():
                st.warning("Bitte Titel eingeben.")
                return

            if datetime.combine(date.today(), end_t) <= datetime.combine(date.today(), start_t):
                st.warning("Ende muss nach Start liegen.")
                return

            st.session_state.termine.append(
                {
                    "datum": d,
                    "start": start_t.strftime("%H:%M"),
                    "ende": end_t.strftime("%H:%M"),
                    "titel": titel.strip(),
                    "typ": typ,
                    "ort": ort.strip(),
                }
            )
            persist_state()
            del st.session_state.quick_add_date
            st.success("Termin gespeichert.")
            st.rerun()

# ---------------------------------------------------
# MAIN
# ---------------------------------------------------
def main() -> None:
    st.set_page_config(layout="wide")
    init_state()
    student = st.session_state.student

    nav_col, content_col = st.columns([1, 12])

    with nav_col:
        st.markdown("### ")

        if st.button("🏠", help="Dashboard", use_container_width=True):
            st.session_state.page = "Dashboard"
            st.rerun()

        if st.button("📚", help="Studienplan", use_container_width=True):
            st.session_state.page = "Studienplan"
            st.rerun()

        if st.button("📅", help="Kalender", use_container_width=True):
            st.session_state.page = "Kalender"
            st.rerun()

        if st.button("⚙️", help="Einstellungen", use_container_width=True):
            st.session_state.page = "Einstellungen"
            st.rerun()

        # Outlook / Teams nur anzeigen, wenn Links gesetzt sind
        if st.session_state.get("outlook_url"):
            st.link_button("📩 Outlook", st.session_state.outlook_url, use_container_width=True)

        if st.session_state.get("teams_url"):
            st.link_button("💬 Teams", st.session_state.teams_url, use_container_width=True)

    with content_col:
        seite = st.session_state.page

        if seite == "Dashboard":
            zeige_dashboard(student)
        elif seite == "Studienplan":
            zeige_studienplan(student)
        elif seite == "Kalender":
            zeige_monatskalender()
        else:
            zeige_einstellungen(student)

if __name__ == "__main__":
    main()