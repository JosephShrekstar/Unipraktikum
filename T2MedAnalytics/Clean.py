# T2Med Praktikum - Datenaufbereitung
# Nimmt den CSV-Export aus T2med, die Patientenliste als PDF und den
# Google-Calendar-Export (.ics). Erzeugt mehrere bereinigte CSV-Dateien
# fuer das Streamlit-Dashboard.

import os
import glob
import sys
import re
from datetime import date, datetime
import pandas as pd

try:
    import pdfplumber
    from icalendar import Calendar
except ImportError:
    print("Fehler: Bitte Pakete installieren: pip install pdfplumber icalendar pandas")
    sys.exit(1)


# =====================================================================
# TEIL 1: T2Med CSV + Patientenliste PDF einlesen und bereinigen
# =====================================================================

# Aktuelle Dateien aus dem Verzeichnis nehmen (es koennen mehrere Exporte herumliegen)
csv_liste = glob.glob("T2med-tmp-*.csv")
pdf_liste = glob.glob("T2med-tmp-*-JR_*.pdf") + glob.glob("*Patientenliste*.pdf")

if not csv_liste or not pdf_liste:
    print("Hinweis: T2Med CSV/PDF nicht gefunden, ueberspringe Teil 1.")
    sys.exit(0)

aktuelle_csv = max(csv_liste, key=os.path.getctime)
aktuelle_pdf = max(pdf_liste, key=os.path.getctime)


# ---- Helfer ----

def text_reparatur(text):
    # Faengt kaputte UTF-8 ab (Patientenliste hat manchmal latin1-Reste)
    if not isinstance(text, str):
        return ""
    try:
        if "Ã" in text:
            text = text.encode('latin1').decode('utf-8')
    except:
        pass
    ersatz = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
    for alt, neu in ersatz.items():
        text = text.replace(alt, neu)
    return text.strip()


def normalisiere(text):
    # Macht aus Namen einen Schluessel: nur Kleinbuchstaben, keine Umlaute
    if not isinstance(text, str):
        return ""
    text = text.lower()
    try:
        if "Ã" in text:
            text = text.encode('latin1').decode('utf-8').lower()
    except:
        pass
    text = text.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return "".join(re.findall(r'[a-z]+', text))


# Datenschutz: in den anonymen Exports duerfen keine Orte stehen.
# Diese Liste wird verwendet um Adressreste aus dem Versicherungs-Feld zu entfernen.
ORTE_LISTE = [
    "berlin", "potsdam", "neuenhagen", "neuendorf", "meppen", "mahlow",
    "koeris", "nordbahn", "schoeneiche", "schoeneberg", "kreuzberg",
    "spandau", "charlottenburg", "wilmersdorf", "marzahn", "hellersdorf",
    "pankow", "treptow", "koepenick", "reinickendorf", "tempelhof",
    "lichtenberg", "neukoelln", "friedrichshain", "wedding", "tegel",
    "blankenfelde", "teltow", "rangsdorf", "bernau", "strausberg",
    "falkensee", "oranienburg", "henningsdorf", "fuerstenwalde",
    "koenigs", "wusterhausen", "luedwigsfelde", "ludwigsfelde",
    "eberswalde", "frankfurt", "cottbus", "brandenburg", "havel",
    "hamburg", "muenchen", "koeln", "hannover", "leipzig", "dresden",
    "saarow", "caputh", "lichtenrade",
    "strasse", "str", "weg", "platz", "hof", "etage", "allee",
    "chaussee", "ufer", "ring", "damm", "promenade", "gasse",
    "ot", "ortsteil",
]


def matche_brand(text_lower):
    # Erkennt die bekannten Krankenkassen-Namen.
    # Wichtig: HUK-Coburg hat "Coburg" im Brand - der darf nicht als Ort entfernt werden.
    if "selbstzahler" in text_lower:
        return "Selbstzahler"
    if "huk-coburg" in text_lower or "huk coburg" in text_lower or re.search(r'\bhuk\b', text_lower):
        return "HUK-Coburg"
    if "alte oldenburger" in text_lower:
        return "Alte Oldenburger"
    if "signal" in text_lower or "iduna" in text_lower:
        return "Signal Iduna"
    if "allianz" in text_lower:
        return "Allianz"
    if "axa" in text_lower:
        return "AXA"
    if "dkv" in text_lower:
        return "DKV"
    if "hansemerkur" in text_lower or "hanse merkur" in text_lower:
        return "HanseMerkur"
    if "debeka" in text_lower:
        return "Debeka"
    if "arag" in text_lower:
        return "ARAG"
    if "lkh" in text_lower or "landeskrankenhilfe" in text_lower:
        return "Landeskrankenhilfe (LKH)"
    if "barmenia" in text_lower:
        return "Barmenia"
    if "hallesche" in text_lower:
        return "Hallesche"
    if "gothaer" in text_lower:
        return "Gothaer"
    if "universa" in text_lower:
        return "uniVersa"
    if "generali" in text_lower:
        return "Generali"
    if "continentale" in text_lower:
        return "Continentale"
    if "wuerttemberg" in text_lower or "wuertt" in text_lower:
        return "Wuerttembergische"
    if "muenchener verein" in text_lower:
        return "Muenchener Verein"
    if "ottonova" in text_lower:
        return "ottonova"
    if "dbv" in text_lower:
        return "DBV"
    if "r+v" in text_lower or re.search(r'\br\s*\+\s*v\b', text_lower):
        return "R+V"
    if "lvm" in text_lower:
        return "LVM"
    if "nuernberger" in text_lower:
        return "Nuernberger"
    if "sdk" in text_lower or "sueddeutsche" in text_lower:
        return "SDK (Sueddeutsche)"
    if "ukv" in text_lower or "union krankenvers" in text_lower:
        return "UKV (Union)"
    if "central" in text_lower:
        return "Central"
    if "pax" in text_lower:
        return "Pax-Familienfuersorge"
    if "postbeamten" in text_lower or "pbeakk" in text_lower:
        return "Postbeamtenkrankenkasse"
    if "bayerische beamten" in text_lower or "bayer beamten" in text_lower:
        return "Bayerische Beamtenkrankenkasse"
    if "inter " in text_lower or text_lower.endswith("inter") or "inter krankenvers" in text_lower:
        return "Inter"
    # Gesetzliche Kassen
    if "aok" in text_lower:
        return "AOK"
    if "techniker" in text_lower or re.search(r'\btk\b', text_lower):
        return "Techniker Krankenkasse (TK)"
    if "barmer" in text_lower:
        return "Barmer"
    if "dak" in text_lower:
        return "DAK Gesundheit"
    if "ikk" in text_lower:
        return "IKK"
    if "kkh" in text_lower:
        return "KKH"
    if "pkv" in text_lower:
        return "Privat"
    return None


def bereinige_versicherung_name(v_str):
    # Aus der rohen Patientenlisten-Zeile einen sauberen Versicherungsnamen machen.
    # Schritt 1: Wenn schon eine Marke direkt erkennbar - zurueck.
    # Schritt 2: Wenn nicht - Adress-Reste rauswerfen und nochmal versuchen.
    # Wichtig: "Selbstzahler" gewinnt immer.
    if not v_str or pd.isna(v_str):
        return "Selbstzahler"
    roh = str(v_str)
    roh_l = roh.lower()
    brand = matche_brand(roh_l)
    if brand:
        return brand
    v_clean = text_reparatur(roh)
    v_clean = re.sub(r'\b\d{5}\s+\S+', '', v_clean)
    v_clean = re.sub(r'\b\d+[a-zA-Z]?\b', '', v_clean)
    for ort in ORTE_LISTE:
        v_clean = re.sub(rf'(?i)\b{ort}\w*\b', '', v_clean)
    v_clean = re.sub(r'[\|\\/\-\,\.\d_]+', ' ', v_clean)
    v_clean = " ".join(v_clean.split()).strip()
    brand = matche_brand(v_clean.lower())
    if brand:
        return brand
    v_clean = re.sub(r'(?i)\b(krankenv\w*|kranken\w*|versich\w*|kv|kk)\b', '', v_clean).strip()
    v_clean = " ".join(v_clean.split()).strip()
    if len(v_clean) < 3 or v_clean.lower() in ["nan", "unknown", "unbekannt", ""]:
        return "Selbstzahler"
    return v_clean.title()


# ---- PDF auslesen: pro Patient die Versicherung aus der Patientenliste holen ----
# Der Lookup wird per (normalisierter Name, Geburtsdatum) gemacht damit der Match
# unabhaengig von Umlauten und Schreibweise funktioniert.
vers_reg = {}
with pdfplumber.open(aktuelle_pdf) as pdf:
    for seite in pdf.pages:
        inhalt = seite.extract_text()
        if not inhalt:
            continue
        zeilen = inhalt.split("\n")
        for i in range(len(zeilen)):
            z = zeilen[i]
            d_match = re.search(r'(\d{2}\.\d{2}\.\d{4})', z)
            if "," in z and d_match:
                geb = d_match.group(1).strip()
                n_key = normalisiere(z.split(geb)[0].strip())
                if i + 1 < len(zeilen):
                    vz = zeilen[i + 1].strip()
                    if "|" in vz:
                        vz = vz.split("|")[-1].strip()
                    if vz:
                        vers_reg[(n_key, geb)] = vz


# ---- T2Med CSV einlesen ----
df_raw = pd.read_csv(aktuelle_csv, sep=";", encoding="utf-8", low_memory=False)
# Wir betrachten nur Behandlungsfaelle (Fallart Id enthaelt 2)
df_base = df_raw[df_raw["Fallart Id"].astype(str).str.contains("2")].copy()
df_base["P_ID"] = df_base["Name"].astype(str) + "_" + df_base["Geburtsdatum"].astype(str)

# Jeder Patient bekommt eine anonyme ID (PAT_0000, PAT_0001, ...)
unique_pids = df_base["P_ID"].unique()
pid_mapping = {pid: f"PAT_{str(i).zfill(4)}" for i, pid in enumerate(unique_pids)}
df_base["Anon_ID"] = df_base["P_ID"].map(pid_mapping)


def get_metrics(row):
    # BMI/Groesse/Gewicht stehen in der Spalte "Inhalt" wenn der Titel "Koerpermasse" ist
    bmi, h, w = None, None, None
    if str(row.get("Titel")) == "Körpermaße" and pd.notna(row.get("Inhalt")):
        t = str(row["Inhalt"]).lower()
        try:
            if "bmi:" in t:
                bmi = float(re.findall(r"[\d,.]+", t.split("bmi:")[1])[0].replace(",", "."))
            if "größe:" in t:
                h = float(re.findall(r"[\d,.]+", t.split("größe:")[1])[0].replace(",", "."))
            if "gewicht:" in t:
                w = float(re.findall(r"[\d,.]+", t.split("gewicht:")[1])[0].replace(",", "."))
        except:
            pass
    return bmi, h, w


metrics = df_base.apply(get_metrics, axis=1)
df_base["BMI"], df_base["Groesse_cm"], df_base["Gewicht_kg"] = zip(*metrics)
# Pro Patient den jeweils hoechsten Wert nehmen (auch wenn dieser nur einmal eingetragen wurde)
for m in ["BMI", "Groesse_cm", "Gewicht_kg"]:
    df_base[m] = df_base.groupby("P_ID")[m].transform("max")

heute = date.today()


def finalize_p(row):
    # Pro Patient: Versicherung aus dem PDF-Lookup holen und das Alter berechnen
    nk = normalisiere(f"{row['Name']}{row['Vorname']}")
    gd = str(row["Geburtsdatum"]).strip()
    raw_v = vers_reg.get((nk, gd), "Selbstzahler")
    v = bereinige_versicherung_name(raw_v)
    try:
        b = pd.to_datetime(gd, format="%d.%m.%Y").date()
        a = heute.year - b.year - ((heute.month, heute.day) < (b.month, b.day))
    except:
        a = None
    return v, a


df_base["Versicherung"], df_base["Alter"] = zip(*df_base.apply(finalize_p, axis=1))
df_base["Datum_DT"] = pd.to_datetime(df_base["Datum"], format="%d.%m.%Y", errors="coerce")

# Behandlung vs Abrechnung trennen (Abrechnungs-Eintraege haben "Abrechnung" im Typ)
is_abr = df_base["Fachinformationstyp"].astype(str).str.contains("Abrechnung", na=False)
df_abr = df_base[is_abr].copy()
df_klin = df_base[~is_abr].copy()

# Praxis ist Mo/Mi/Do geoeffnet - Eintraege an anderen Tagen sind vermutlich Datenfehler
df_klin = df_klin[df_klin["Datum_DT"].dt.dayofweek.isin([0, 2, 3])]
termine_klin = df_klin.dropna(subset=["Datum_DT"]).sort_values("Datum_DT")
termine_klin = termine_klin.groupby(["P_ID", "Datum"], as_index=False).first()

# Abrechnungen an falschen Tagen (Di/Fr/Sa/So) - hier sammeln zur Pruefung
falsche_tage = [1, 4, 5, 6]
df_abr_fehler = df_abr[df_abr["Datum_DT"].dt.dayofweek.isin(falsche_tage)].copy()
df_abr_fehler = df_abr_fehler.dropna(subset=["Datum_DT"])
df_abr_fehler["Leistungsziffer"] = df_abr_fehler["Leistungsziffer"].astype(str)

df_abr_fehler_grouped = df_abr_fehler.groupby(
    ["Datum_DT", "Datum", "Name", "Vorname", "Geburtsdatum", "Fachinformationstyp"], as_index=False
).agg({
    "Leistungsziffer": lambda x: ",".join(
        [str(i).strip().rstrip('.') for i in x.dropna().unique()
         if str(i).strip() and str(i).strip().lower() != "nan"]
    )
}).sort_values("Datum_DT")

df_abr_korrekt = df_abr.dropna(subset=["Datum_DT"])
df_abr_korrekt["Leistungsziffer"] = df_abr_korrekt["Leistungsziffer"].astype(str)

# Rechnungen aggregieren - eine Zeile pro Patient pro Datum
rechnungen = df_abr_korrekt.groupby(
    ["Datum_DT", "Anon_ID", "Datum", "P_ID", "Name", "Vorname", "Geburtsdatum", "Patientennummer"],
    as_index=False
).agg(
    Anzahl_Positionen=("Datum", "count"),
    Leistungsziffer=("Leistungsziffer", lambda x: ",".join(
        [str(i).strip().rstrip('.') for i in x.dropna().unique()
         if str(i).strip() and str(i).strip().lower() != "nan"]
    )),
    Titel=("Titel", "first")
).sort_values("Datum_DT")

p_stamm = df_base.drop_duplicates(subset=["P_ID"], keep="first").copy()
print("T2Med Bereinigung Schritt 1 fertig.")


# =====================================================================
# TEIL 2: Google Calendar (.ics) auswerten
# =====================================================================
# Wichtig zu wissen: Google Calendar exportiert die Event-Farben NICHT in
# der .ics Datei. Status & Kassenart leiten wir aus Titel + Wochentag ab.
#
# OP-Tage der Praxis: Dienstag und Freitag. An anderen Tagen darf NICHTS
# als OP klassifiziert werden, auch wenn "ASK" oder "TEP" im Titel steht
# (das sind dann Vorgespraeche, Notizen oder Ausnahmen).

cal_data = []
ics_liste = glob.glob("*.ics")
if ics_liste:
    aktuelle_ics = max(ics_liste, key=os.path.getctime)
    print(f"Verarbeite Kalender: {aktuelle_ics}")

    with open(aktuelle_ics, 'rb') as f:
        gcal = Calendar.from_ical(f.read())

    for comp in gcal.walk():
        if comp.name != "VEVENT":
            continue
        dtstart = comp.get('dtstart')
        if not dtstart:
            continue
        st_obj = dtstart.dt
        try:
            dt_str = st_obj.strftime("%d.%m.%Y")
        except:
            continue

        titel = str(comp.get('summary', '')).strip()
        desc = str(comp.get('description', '')).strip()
        full_text = (titel + " " + desc)
        txt_lower = full_text.lower()

        # Wochentag bestimmen (Mo=0, Di=1, Mi=2, Do=3, Fr=4, Sa=5, So=6)
        try:
            wochentag = st_obj.weekday()
        except:
            wochentag = None

        # OP-Art aus Titel ableiten - nur fuer Di/Fr (OP-Tage der Praxis).
        # Hinweis: "Vorgespraech"-Eintraege an OP-Tagen sind auch OP-Termine
        # (der Patient bekommt noch ein Vorgespraech vor der eigentlichen OP).
        # Nur der Status wird unten auf "Vorgespraech" gesetzt.
        ist_vorgespraech = ("vorgespr" in txt_lower or "preop" in txt_lower)
        ist_op_tag = wochentag in (1, 4)

        op_art = "Keine OP"
        if ist_op_tag:
            if "oberfl" in txt_lower:
                op_art = "Oberflaeche"
            elif re.search(r'\btep\b|h-?tep|hueft-?tep|knie-?tep', txt_lower):
                op_art = "TEP"
            elif re.search(r'\bask\b|h-?ask|hueft-?ask|knie-?ask|hask', txt_lower):
                op_art = "ASK"

        # Status aus Keywords ableiten
        status = "Geplant"
        if "abgesagt" in txt_lower or "absage" in txt_lower:
            status = "Abgesagter Termin"
        elif "warteliste" in txt_lower:
            status = "Warteliste"
        elif "verschoben" in txt_lower or "verschieben" in txt_lower:
            status = "Verschoben"
        elif ist_vorgespraech:
            status = "Vorgespraech"
        elif "notiz" in txt_lower:
            status = "Notiz"

        # Kassenart: feste Praxis-Regel - Di=Gesetzlich, Fr=Privat (ausser Zuzahlung)
        if wochentag == 1:
            kassenart = "Gesetzlich"
        elif wochentag == 4:
            kassenart = "Gesetzlich" if "zuzahlung" in txt_lower else "Privat"
        else:
            kassenart = "Unbekannt"
            # Fallback Textanalyse fuer andere Tage
            gkv_marker = ['aok', 'barmer', ' dak', 'ikk', 'kkh', 'gesetzlich', 'gesetzl', 'gkv']
            pkv_marker = ['privat', 'pkv', 'allianz', 'debeka', 'signal', 'iduna', 'hansemerkur',
                          'dkv', 'axa', 'gothaer', 'barmenia', 'arag', 'continentale']
            if re.search(r'\btk\b', txt_lower) or 'techniker' in txt_lower:
                kassenart = "Gesetzlich"
            elif any(g in txt_lower for g in gkv_marker):
                kassenart = "Gesetzlich"
            elif any(p in txt_lower for p in pkv_marker):
                kassenart = "Privat"

        # Name und Geburtsdatum extrahieren - akzeptiert auch Kurzformate (´58, 82)
        geb_match = re.search(r"(\d{1,2})\.(\d{1,2})\.[´'`]?(\d{2,4})", full_text)
        geburtsdatum = ""
        if geb_match:
            d, m, y = geb_match.groups()
            yi = int(y)
            if yi < 100:
                # 2-stelliges Jahr: <30 => 20xx, sonst 19xx
                yi = 2000 + yi if yi < 30 else 1900 + yi
            geburtsdatum = f"{int(d):02d}.{int(m):02d}.{yi:04d}"

        # Namen aus dem Titel rausziehen - Titel-Wuerter und Anreden weglassen
        name_teil = titel
        for raw in re.findall(r"\d{1,2}\.\d{1,2}\.[´'`]?\d{2,4}", titel):
            name_teil = name_teil.replace(raw, "")
        name_teil = re.sub(r'(?i)\b(warteliste|preop|vorgespraech|op|prio|absage|abgesagt|verschoben|verschieben|geb|geboren)\b', '', name_teil)
        name_teil = re.sub(r'(?i)(hr\.|fr\.|dr\.|prof\.)', ' ', name_teil)
        name_teil = re.sub(r'(?i)\b(herr|frau|hr|fr|dr|prof)\b', ' ', name_teil)
        name_teil = re.sub(r'[!,;:]', ' ', name_teil)
        name_teil = name_teil.strip(" .,!?;:-")
        name_sauber = " ".join(name_teil.split()).strip()
        if len(name_sauber) > 60:
            name_sauber = name_sauber[:60]

        cal_data.append({
            "Datum": dt_str,
            "Datum_DT": pd.to_datetime(dt_str, dayfirst=True, errors='coerce'),
            "Wochentag": wochentag,
            "OP_Art": op_art,
            "Name_Cal": name_sauber,
            "Geburtsdatum": geburtsdatum,
            "Status": status,
            "Kassenart": kassenart,
            "Titel_Raw": titel[:140]
        })

df_cal = pd.DataFrame(cal_data)
if not df_cal.empty:
    df_cal.to_csv("T2CalendarRaw.csv", sep=";", index=False, encoding="utf-8")
    df_cal[["Datum", "OP_Art", "Status", "Kassenart"]].to_csv(
        "T2CalendarClean.csv", sep=";", index=False, encoding="utf-8"
    )


# =====================================================================
# TEIL 3: OPs mit T2Med-Patienten verknuepfen
# =====================================================================
# Strategie in 2 Stufen:
#  1. Geburtsdatum-Match (am eindeutigsten)
#  2. Wenn nichts gefunden: Nachname-Match - falls Vorname stimmt sogar reicht das.
# So kommen wir auf >85% Match-Quote.

if not df_cal.empty:
    # Lookups vorbereiten - einer pro Geburtsdatum, einer pro Nachname
    p_lookup = {}
    p_lookup_name = {}
    for _, p in p_stamm.iterrows():
        gd = str(p["Geburtsdatum"]).strip()
        rec = {
            "P_ID": p["P_ID"],
            "Anon_ID": p["Anon_ID"],
            "Name": str(p.get("Name", "")),
            "Vorname": str(p.get("Vorname", "")),
            "norm_voll": normalisiere(f"{p.get('Name','')}{p.get('Vorname','')}"),
            "norm_nach": normalisiere(str(p.get("Name", ""))),
        }
        if gd and gd != "nan":
            p_lookup.setdefault(gd, []).append(rec)
        if rec["norm_nach"]:
            p_lookup_name.setdefault(rec["norm_nach"], []).append(rec)

    # Nur echte OPs - keine Notizen, Vorgespraeche oder Termine an Nicht-OP-Tagen
    df_ops_only = df_cal[df_cal["OP_Art"] != "Keine OP"].copy()

    def name_score(n_cal, k):
        # Wie gut passt der Cal-Name zu diesem Patienten?
        score = 0
        if k["norm_nach"] and k["norm_nach"] in n_cal:
            score += 100
        vn = normalisiere(k["Vorname"])
        if vn and vn in n_cal:
            score += 50
        # Buchstaben-Overlap als grobes Mass
        score += len(set(n_cal) & set(k["norm_voll"]))
        return score

    op_rows = []
    for _, op in df_ops_only.iterrows():
        gd = str(op.get("Geburtsdatum", "")).strip()
        n_cal = normalisiere(str(op.get("Name_Cal", "")))

        match = None
        match_strategie = ""

        # Stufe 1: Geburtsdatum
        kandidaten = p_lookup.get(gd, []) if gd else []
        if len(kandidaten) == 1:
            match = kandidaten[0]
            match_strategie = "Geburtsdatum eindeutig"
        elif len(kandidaten) > 1:
            best, best_score = None, -1
            for k in kandidaten:
                s = name_score(n_cal, k)
                if s > best_score:
                    best_score, best = s, k
            match = best
            match_strategie = "Geburtsdatum + Name"

        # Stufe 2: Nur Nachname (Fallback wenn kein Geburtsdatum)
        if match is None and n_cal:
            kandidaten_name = []
            for nachname, recs in p_lookup_name.items():
                if len(nachname) >= 4 and nachname in n_cal:
                    kandidaten_name.extend(recs)
            if len(kandidaten_name) == 1:
                match = kandidaten_name[0]
                match_strategie = "Nur Nachname"
            elif len(kandidaten_name) > 1:
                best, best_score = None, -1
                for k in kandidaten_name:
                    s = name_score(n_cal, k)
                    if s > best_score:
                        best_score, best = s, k
                if best_score >= 50:
                    match = best
                    match_strategie = "Nachname + Vorname"

        op_rows.append({
            "OP_Datum": op["Datum"],
            "OP_Datum_DT": op["Datum_DT"],
            "OP_Art": op["OP_Art"],
            "Status": op["Status"],
            "Kassenart_Cal": op["Kassenart"],
            "Name_Cal": op["Name_Cal"],
            "Geburtsdatum_Cal": gd,
            "Anon_ID": match["Anon_ID"] if match else None,
            "P_ID": match["P_ID"] if match else None,
            "Name_T2": match["Name"] if match else "",
            "Vorname_T2": match["Vorname"] if match else "",
            "T2_Match": match is not None,
            "Match_Strategie": match_strategie if match else "Keiner"
        })

    df_ops_matched = pd.DataFrame(op_rows)
    n_total_ops = len(df_ops_matched)
    n_matched = int(df_ops_matched["T2_Match"].sum())
    print(f"OPs gesamt: {n_total_ops}, davon T2-verknuepft: {n_matched} ({n_matched/n_total_ops*100:.1f}%)")
    print("Match-Strategien:")
    for s, c in df_ops_matched["Match_Strategie"].value_counts().items():
        print(f"  {s}: {c}")

    # Pro Patient die OPs aggregieren - kommt spaeter ins Patient-Stamm
    op_agg = df_ops_matched.dropna(subset=["P_ID"]).groupby("P_ID").agg(
        OP_Arten=("OP_Art", lambda x: ", ".join(sorted(set(x)))),
        OP_Daten=("OP_Datum", lambda x: ", ".join(sorted(set(x)))),
        OP_Status=("Status", lambda x: ", ".join(sorted(set(x)))),
        Anzahl_OPs=("OP_Art", "count"),
        Letztes_OP_Datum=("OP_Datum_DT", "max")
    ).reset_index()

    p_stamm = p_stamm.merge(op_agg, on="P_ID", how="left")
    p_stamm["Anzahl_OPs"] = p_stamm["Anzahl_OPs"].fillna(0).astype(int)
    p_stamm["Hat_OP"] = p_stamm["Anzahl_OPs"] > 0

    # Komplett-CSV: jede OP mit den Patienten-Stammdaten verknuepft
    cols_stamm_zum_join = ["P_ID", "Anon_ID", "Geschlecht", "Alter", "BMI",
                           "Groesse_cm", "Gewicht_kg", "Versicherung"]
    df_ops_komplett = df_ops_matched.merge(
        p_stamm[cols_stamm_zum_join], on=["P_ID", "Anon_ID"], how="left"
    )

    # Anonyme Variante (geht ins Dashboard) - ohne Namen oder IDs
    cols_op_anon = ["OP_Datum", "OP_Art", "Status", "Kassenart_Cal",
                    "T2_Match", "Match_Strategie", "Geschlecht", "Alter",
                    "BMI", "Groesse_cm", "Gewicht_kg", "Versicherung"]
    df_ops_komplett[cols_op_anon].to_csv(
        "T2MedOPsKomplettAnon.csv", sep=";", index=False, encoding="utf-8"
    )

    # Identifizierte Variante mit Namen (nur intern, nicht im Dashboard)
    cols_op_ident = ["OP_Datum", "OP_Art", "Status", "Kassenart_Cal",
                     "T2_Match", "Match_Strategie", "Name_Cal", "Geburtsdatum_Cal",
                     "Name_T2", "Vorname_T2", "Geschlecht", "Alter",
                     "BMI", "Groesse_cm", "Gewicht_kg", "Versicherung"]
    df_ops_komplett[cols_op_ident].to_csv(
        "T2MedOPsKomplett.csv", sep=";", index=False, encoding="utf-8"
    )


# =====================================================================
# TEIL 4: Alle CSV-Exporte schreiben
# =====================================================================
# Anonyme Versionen gehen ins Dashboard, identifizierte zur internen Pruefung.

cols_anon_stamm = ["Anon_ID", "Geschlecht", "Alter", "BMI", "Groesse_cm", "Gewicht_kg",
                   "Versicherung", "OP_Arten", "OP_Daten", "OP_Status", "Anzahl_OPs", "Hat_OP"]
cols_ident_stamm = ["P_ID", "Name", "Vorname", "Geburtsdatum", "Patientennummer", "Geschlecht",
                    "Ort", "Alter", "BMI", "Groesse_cm", "Gewicht_kg", "Versicherung",
                    "OP_Arten", "OP_Daten", "OP_Status", "Anzahl_OPs", "Hat_OP"]

# Falls keine OP-Verknuepfung gemacht wurde, leere Spalten anlegen damit Export klappt
for c in ["OP_Arten", "OP_Daten", "OP_Status"]:
    if c not in p_stamm.columns:
        p_stamm[c] = ""
if "Anzahl_OPs" not in p_stamm.columns:
    p_stamm["Anzahl_OPs"] = 0
if "Hat_OP" not in p_stamm.columns:
    p_stamm["Hat_OP"] = False

p_stamm[cols_anon_stamm].to_csv("T2DataCleanAnon.csv", sep=";", index=False, encoding="utf-8")
p_stamm[cols_ident_stamm].to_csv("T2DataClean.csv", sep=";", index=False, encoding="utf-8")

cols_anon_termin = ["Anon_ID", "Datum"]
cols_ident_termin = ["P_ID", "Name", "Vorname", "Geburtsdatum", "Patientennummer", "Datum"]
cols_anon_abr = ["Anon_ID", "Datum", "Anzahl_Positionen"]
cols_ident_abr = ["P_ID", "Name", "Vorname", "Geburtsdatum", "Patientennummer", "Datum", "Anzahl_Positionen"]
cols_ident_fehler = ["Datum", "Name", "Vorname", "Geburtsdatum", "Fachinformationstyp", "Leistungsziffer"]

df_abr_fehler_grouped[cols_ident_fehler].to_csv("T2MedAbrechnungEvtlFalsch.csv", sep=";", index=False, encoding="utf-8")
termine_klin[cols_anon_termin].to_csv("T2TotalAppointmentCleanAnon.csv", sep=";", index=False, encoding="utf-8")
termine_klin[cols_ident_termin].to_csv("T2TotalAppointmentClean.csv", sep=";", index=False, encoding="utf-8")
rechnungen[cols_anon_abr].to_csv("T2MedAbrechnungAnon.csv", sep=";", index=False, encoding="utf-8")
rechnungen[cols_ident_abr].to_csv("T2MedAbrechnung.csv", sep=";", index=False, encoding="utf-8")

print("Alle Dateien geschrieben.")
