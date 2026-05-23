# T2Med Analytics Dashboard
# Streamlit-Oberflaeche zur Auswertung der bereinigten T2Med-Daten.
# Die CSVs muessen vorher mit Clean.py erzeugt worden sein.

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, date

st.set_page_config(
    page_title="T2Med | Sportorthopaedie Analytics",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# STYLING - bewusst zurueckhaltend, damit Dark Mode funktioniert.
# Keine erzwungenen Hintergrundfarben.
# ============================================================
st.markdown("""
<style>
.main-header {
    background: linear-gradient(135deg, #0F172A 0%, #1E40AF 100%);
    padding: 24px 32px;
    border-radius: 16px;
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 10px 25px -5px rgba(15,23,42,0.2);
}
.main-header h1 { color: white; margin: 0; font-size: 30px; font-weight: 700; }
.main-header p { color: #CBD5E1; margin: 6px 0 0 0; font-size: 14px; }

.kpi-card {
    background: rgba(127, 127, 127, 0.08);
    border: 1px solid rgba(127, 127, 127, 0.2);
    border-left: 4px solid #3B82F6;
    border-radius: 14px;
    padding: 20px 22px;
    height: 100%;
    margin-bottom: 12px;
    color: inherit;
}
.kpi-card.green  { border-left-color: #10B981; }
.kpi-card.amber  { border-left-color: #F59E0B; }
.kpi-card.rose   { border-left-color: #F43F5E; }
.kpi-card.violet { border-left-color: #8B5CF6; }

.kpi-value { font-size: 30px; font-weight: 700; margin: 0; line-height: 1.1; color: inherit; }
.kpi-label { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;
             margin-top: 4px; opacity: 0.75; color: inherit; }
.kpi-sub   { font-size: 11px; margin-top: 2px; opacity: 0.6; color: inherit; }

.section-title {
    font-size: 17px;
    font-weight: 600;
    margin: 18px 0 8px 0;
    padding-bottom: 6px;
    border-bottom: 2px solid rgba(127, 127, 127, 0.25);
    color: inherit;
}

.info-box {
    background: rgba(59, 130, 246, 0.12);
    border-left: 4px solid #3B82F6;
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 13px;
    margin: 8px 0;
    color: inherit;
}

.warn-box {
    background: rgba(245, 158, 11, 0.12);
    border-left: 4px solid #F59E0B;
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 13px;
    margin: 8px 0;
    color: inherit;
}

div[data-testid="stTabs"] button { font-size: 14px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# AUTH - simples Passwort fuer Demo-Zwecke
# ============================================================
if "auth" not in st.session_state:
    st.session_state["auth"] = False
if not st.session_state["auth"]:
    st.markdown("### Zugang T2Med Analytics")
    pwd = st.text_input("Passwort:", type="password")
    if pwd == "T2Med2026":
        st.session_state["auth"] = True
        st.rerun()
    st.stop()


# ============================================================
# DATEN LADEN - lese die von Clean.py erzeugten CSVs
# ============================================================
# Konstanten fuer die Wochentag-Anzeige
WT_DE = {0: 'Montag', 1: 'Dienstag', 2: 'Mittwoch', 3: 'Donnerstag',
         4: 'Freitag', 5: 'Samstag', 6: 'Sonntag'}
WT_KURZ = {0: 'Mo', 1: 'Di', 2: 'Mi', 3: 'Do', 4: 'Fr', 5: 'Sa', 6: 'So'}
WT_ORD = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']


def alter_gruppe(x):
    # Jahrzehnt-Klassifikation fuer Altersgruppen-Diagramme
    try:
        a = int(x)
        if a < 20: return "<20"
        if a < 30: return "20-29"
        if a < 40: return "30-39"
        if a < 50: return "40-49"
        if a < 60: return "50-59"
        if a < 70: return "60-69"
        if a < 80: return "70-79"
        return "80+"
    except:
        return "Unbekannt"


def bmi_kat(b):
    # WHO-Klassifikation fuer BMI
    if pd.isna(b): return "Unbekannt"
    if b < 18.5: return "Untergewicht"
    if b < 25: return "Normal"
    if b < 30: return "Uebergewicht"
    if b < 35: return "Adipositas I"
    if b < 40: return "Adipositas II"
    return "Adipositas III"


def set_typ(v):
    # Hausregel: alles was nicht "Selbstzahler" ist, ist "Privat".
    if pd.isna(v):
        return "Selbstzahler"
    return "Selbstzahler" if "selbstzahler" in str(v).lower() else "Privat"


@st.cache_data
def load_data():
    try:
        df_t = pd.read_csv("T2TotalAppointmentCleanAnon.csv", sep=";", encoding="utf-8")
        df_p = pd.read_csv("T2DataCleanAnon.csv", sep=";", encoding="utf-8")
        df_a = pd.read_csv("T2MedAbrechnungAnon.csv", sep=";", encoding="utf-8")

        for df in [df_t, df_a]:
            df['Datum_DT'] = pd.to_datetime(df['Datum'], dayfirst=True, errors='coerce')
            df['Wochentag_Nr'] = df['Datum_DT'].dt.dayofweek

        # Patienten anreichern
        df_p['Altersgruppe'] = df_p['Alter'].apply(alter_gruppe)
        df_p['Versicherungs_Typ'] = df_p['Versicherung'].apply(set_typ)
        df_p['BMI_Kategorie'] = df_p['BMI'].apply(bmi_kat)

        merge_cols = ['Anon_ID', 'Alter', 'Geschlecht', 'BMI', 'Groesse_cm',
                      'Gewicht_kg', 'Versicherung', 'Versicherungs_Typ',
                      'Altersgruppe', 'BMI_Kategorie', 'Hat_OP', 'Anzahl_OPs']
        df_t = pd.merge(df_t, df_p[merge_cols], on='Anon_ID', how='left')
        df_a = pd.merge(df_a, df_p[merge_cols], on='Anon_ID', how='left')

        # OPs aus dem komplett-CSV
        try:
            df_ops = pd.read_csv("T2MedOPsKomplettAnon.csv", sep=";", encoding="utf-8")
            df_ops['Datum_DT'] = pd.to_datetime(df_ops['OP_Datum'], dayfirst=True, errors='coerce')
            df_ops['Wochentag_Nr'] = df_ops['Datum_DT'].dt.dayofweek
            df_ops['Wochentag'] = df_ops['Wochentag_Nr'].map(WT_DE)
            # Klassifikation: alles ausser Abgesagt = OP-Termin
            df_ops['Termin_Klasse'] = df_ops['Status'].apply(
                lambda s: "Abgesagt" if "abgesagt" in str(s).lower() else "OP Termin"
            )
        except FileNotFoundError:
            df_ops = pd.DataFrame()

        return df_t, df_p, df_a, df_ops
    except Exception as e:
        st.error(f"Fehler beim Laden: {e}")
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


df_termine, df_patienten, df_abrechnung, df_ops = load_data()


# ---- Helper-Funktionen fuer wiederkehrende KPI-Karten ----
def kpi(label, value, sub="", color=""):
    klass = "kpi-card" + (" " + color if color else "")
    sub_html = f"<div class='kpi-sub'>{sub}</div>" if sub else ""
    return f"<div class='{klass}'><div class='kpi-value'>{value}</div><div class='kpi-label'>{label}</div>{sub_html}</div>"


def setze_kpis(spec):
    # spec: Liste von 4 Tupeln (label, value, sub, color)
    cols = st.columns(len(spec))
    for c, (label, value, sub, color) in zip(cols, spec):
        c.markdown(kpi(label, value, sub, color), unsafe_allow_html=True)


def section(titel):
    st.markdown(f"<div class='section-title'>{titel}</div>", unsafe_allow_html=True)


# ============================================================
# SIDEBAR FILTER
# ============================================================
st.sidebar.markdown("## Filter & Einstellungen")
st.sidebar.markdown("**Zeitraum**")

# max_d aus allen Datenquellen plus heute - sonst zeigt "Diesen Monat" nichts
# wenn die Termin-Daten vor dem aktuellen Monat enden.
heute = pd.Timestamp(date.today())
candidates_max = [heute]
candidates_min = []
for df in [df_termine, df_ops, df_abrechnung]:
    if not df.empty and 'Datum_DT' in df.columns:
        mn = df['Datum_DT'].min()
        mx = df['Datum_DT'].max()
        if pd.notna(mn): candidates_min.append(mn)
        if pd.notna(mx): candidates_max.append(mx)
min_d = min(candidates_min) if candidates_min else heute
max_d = max(candidates_max) if candidates_max else heute

zeitraum = st.sidebar.selectbox(
    "Vordefiniert",
    ["Gesamter Zeitraum", "Dieses Jahr", "Letzte 365 Tage",
     "Letzte 90 Tage", "Diesen Monat", "Benutzerdefiniert"]
)
if zeitraum == "Dieses Jahr":
    start_d, end_d = heute.replace(month=1, day=1), max_d
elif zeitraum == "Diesen Monat":
    start_d, end_d = heute.replace(day=1), max_d
elif zeitraum == "Letzte 90 Tage":
    start_d, end_d = heute - timedelta(days=90), max_d
elif zeitraum == "Letzte 365 Tage":
    start_d, end_d = heute - timedelta(days=365), max_d
elif zeitraum == "Benutzerdefiniert":
    sd, ed = st.sidebar.date_input(
        "Bereich",
        value=(min_d.date(), max_d.date()),
        min_value=min_d.date(), max_value=max_d.date()
    )
    start_d, end_d = pd.Timestamp(sd), pd.Timestamp(ed)
else:
    start_d, end_d = min_d, max_d
start_ts, end_ts = pd.Timestamp(start_d), pd.Timestamp(end_d)

st.sidebar.markdown("**Patienten**")
if not df_patienten.empty:
    v_typs = df_patienten['Versicherungs_Typ'].dropna().unique().tolist()
    sel_typ = st.sidebar.multiselect("Tarifgruppe", v_typs, default=v_typs)

    alle_vers = sorted(df_patienten['Versicherung'].dropna().unique().tolist())
    sel_vers = st.sidebar.multiselect("Konkrete Versicherung (optional)", alle_vers, default=[])

    gs = df_patienten['Geschlecht'].dropna().unique().tolist()
    sel_gs = st.sidebar.multiselect("Geschlecht", gs, default=gs)

    # Slider mit voller Datenrange als Default
    def slider_range(col, default_lo, default_hi, step=1.0, label=None):
        if col in df_patienten.columns and not df_patienten[col].isna().all():
            lo = float(df_patienten[col].min(skipna=True))
            hi = float(df_patienten[col].max(skipna=True))
        else:
            lo, hi = float(default_lo), float(default_hi)
        return st.sidebar.slider(label or col, lo, hi, (lo, hi), step=step)

    sel_alter = slider_range('Alter', 0, 120, step=1.0, label='Alter')
    sel_bmi = slider_range('BMI', 10, 60, step=0.1, label='BMI')
    sel_groesse = slider_range('Groesse_cm', 100, 220, step=1.0, label='Groesse (cm)')
    sel_gewicht = slider_range('Gewicht_kg', 30, 200, step=1.0, label='Gewicht (kg)')

    nan_einschliessen = st.sidebar.checkbox(
        "Patienten ohne Messwerte einbeziehen", value=True,
        help="Wenn deaktiviert, werden Patienten mit fehlenden Alter/BMI/Groesse/Gewicht ausgeblendet."
    )
    nur_mit_op = st.sidebar.checkbox("Nur Patienten mit OP", value=False)
else:
    sel_typ, sel_vers, sel_gs = [], [], []
    sel_alter, sel_bmi = (0, 120), (10.0, 60.0)
    sel_groesse, sel_gewicht = (100.0, 220.0), (30.0, 200.0)
    nan_einschliessen = True
    nur_mit_op = False


def patient_mask(df):
    # Filtert das Patienten-DF nach allen Sidebar-Einstellungen.
    # NaN-Werte werden je nach Checkbox-Setting eingeschlossen oder nicht.
    if df.empty:
        return df
    m_typ = df['Versicherungs_Typ'].isin(sel_typ) if sel_typ else pd.Series([True]*len(df), index=df.index)
    m_vers = df['Versicherung'].isin(sel_vers) if sel_vers else pd.Series([True]*len(df), index=df.index)
    m_gs = df['Geschlecht'].isin(sel_gs) if sel_gs else pd.Series([True]*len(df), index=df.index)

    def rg(col, lo, hi):
        if col not in df.columns:
            return pd.Series([True]*len(df), index=df.index)
        if nan_einschliessen:
            return df[col].isna() | ((df[col] >= lo) & (df[col] <= hi))
        return (df[col] >= lo) & (df[col] <= hi)

    out = df[m_typ & m_vers & m_gs
             & rg('Alter', *sel_alter)
             & rg('BMI', *sel_bmi)
             & rg('Groesse_cm', *sel_groesse)
             & rg('Gewicht_kg', *sel_gewicht)]
    if nur_mit_op and 'Hat_OP' in out.columns:
        out = out[out['Hat_OP'] == True]
    return out


df_p_filt_base = patient_mask(df_patienten)
valid_pids_all = df_p_filt_base['Anon_ID'].tolist() if not df_p_filt_base.empty else []


def zeit_pat_filter(df):
    # Auf Zeitraum + erlaubte Patient-IDs einschraenken
    if df.empty:
        return df
    return df[(df['Datum_DT'] >= start_ts) & (df['Datum_DT'] <= end_ts) & (df['Anon_ID'].isin(valid_pids_all))]


df_t_filt = zeit_pat_filter(df_termine)
df_a_filt = zeit_pat_filter(df_abrechnung)

# Patienten die im Zeitraum aktiv waren (fuer Biometrie und Tab-Header KPIs)
pids_im_zeitraum = set()
for df in [df_t_filt, df_a_filt]:
    if not df.empty:
        pids_im_zeitraum.update(df['Anon_ID'].unique())
if not df_ops.empty:
    ops_im_range = df_ops[(df_ops['Datum_DT'] >= start_ts) & (df_ops['Datum_DT'] <= end_ts)]
    if 'Anon_ID' in ops_im_range.columns:
        pids_im_zeitraum.update(ops_im_range['Anon_ID'].dropna().unique())

df_p_filt = df_p_filt_base[df_p_filt_base['Anon_ID'].isin(pids_im_zeitraum)] if pids_im_zeitraum else df_p_filt_base.iloc[0:0]

df_ops_filt = df_ops[(df_ops['Datum_DT'] >= start_ts) & (df_ops['Datum_DT'] <= end_ts)] if not df_ops.empty else pd.DataFrame()


# Header
st.markdown(f"""
<div class='main-header'>
    <h1>T2Med Analytics</h1>
    <p>Sportorthopaedie | Zeitraum: {start_d.strftime('%d.%m.%Y')} bis {end_d.strftime('%d.%m.%Y')}</p>
</div>
""", unsafe_allow_html=True)

tabs = st.tabs([
    "Klinische Performance",
    "Patientenstruktur",
    "Abrechnungs-Controlling",
    "Biometrie",
    "OP-Management",
])


# ============================================================
# TAB 1: KLINISCHE PERFORMANCE
# ============================================================
# Zeigt wie viele Patienten im Zeitraum kamen, wie viele Termine es gab,
# und wie sich das ueber Wochentage und Monate verteilt.
with tabs[0]:
    if df_t_filt.empty:
        st.info("Keine Behandlungstermine fuer diese Filter-Kombination.")
    else:
        tage_aktiv = df_t_filt['Datum_DT'].nunique()
        besuche_gesamt = len(df_t_filt)
        schnitt = besuche_gesamt / tage_aktiv if tage_aktiv > 0 else 0
        wdh = df_t_filt.groupby('Anon_ID').size()
        anteil_wdh = (wdh > 1).sum() / len(wdh) * 100 if len(wdh) > 0 else 0

        setze_kpis([
            ("Patienten im Zeitraum", f"{len(df_p_filt):,}", "", "violet"),
            ("Behandlungstermine", f"{besuche_gesamt:,}", "Anzahl Patientenbesuche", "green"),
            ("Sprechtage", f"{tage_aktiv:,}", "", ""),
            ("Patienten pro Sprechtag", f"{schnitt:.1f}", f"Wiederkehrer: {anteil_wdh:.1f}%", "amber"),
        ])

        section("Behandlungstermine im Zeitverlauf")
        df_v = df_t_filt.groupby('Datum_DT').size().reset_index(name='Besuche')
        fig = px.area(df_v, x='Datum_DT', y='Besuche', template="plotly_white",
                      color_discrete_sequence=['#1E40AF'])
        fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

        # Zwei Karten nebeneinander: Wochentage + Versicherungstyp
        c1, c2 = st.columns(2)
        with c1:
            section("Wochentage (Praxis Mo/Mi/Do)")
            df_w = df_t_filt.groupby('Wochentag_Nr').size().reset_index(name='Anzahl')
            df_w['Wochentag'] = df_w['Wochentag_Nr'].map(WT_DE)
            df_w = df_w.dropna(subset=['Wochentag'])
            if not df_w.empty:
                fig = px.bar(df_w, x='Wochentag', y='Anzahl', template="plotly_white",
                             color='Anzahl', color_continuous_scale='Blues', text='Anzahl')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=320, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("Termine nach Versicherungstyp")
            df_vt = df_t_filt.groupby('Versicherungs_Typ').size().reset_index(name='Anzahl')
            if not df_vt.empty:
                fig = px.bar(df_vt, x='Versicherungs_Typ', y='Anzahl', template="plotly_white",
                             color='Versicherungs_Typ',
                             color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'},
                             text='Anzahl')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        # Heatmap Monat x Jahr - zeigt Saisonalitaet und Trends
        section("Aktivitaets-Heatmap (Monat x Jahr)")
        df_h = df_t_filt.copy()
        df_h['Jahr'] = df_h['Datum_DT'].dt.year
        df_h['Monat'] = df_h['Datum_DT'].dt.month
        pivot = df_h.groupby(['Jahr', 'Monat']).size().reset_index(name='Besuche')
        if not pivot.empty:
            pivot_p = pivot.pivot(index='Monat', columns='Jahr', values='Besuche').fillna(0)
            monat_namen = {1: 'Jan', 2: 'Feb', 3: 'Mrz', 4: 'Apr', 5: 'Mai', 6: 'Jun',
                           7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Dez'}
            pivot_p.index = pivot_p.index.map(monat_namen)
            fig = px.imshow(pivot_p, color_continuous_scale='Blues', aspect='auto',
                            text_auto=True, template="plotly_white")
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                              xaxis_title="Jahr", yaxis_title="Monat")
            st.plotly_chart(fig, use_container_width=True)

        section("Trend nach Versicherungstyp (monatlich)")
        df_vz = df_t_filt.groupby([pd.Grouper(key='Datum_DT', freq='ME'), 'Versicherungs_Typ']).size().reset_index(name='Anzahl')
        if not df_vz.empty:
            fig = px.line(df_vz, x='Datum_DT', y='Anzahl', color='Versicherungs_Typ',
                          template="plotly_white", markers=True,
                          color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'})
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)


# ============================================================
# TAB 2: PATIENTENSTRUKTUR
# ============================================================
# Demografische Kennzahlen, Versicherungsmix, Wiedervorstellungs-Verhalten.
with tabs[1]:
    if df_p_filt.empty:
        st.warning("Keine Patienten im aktuellen Zeitraum mit diesen Filtern.")
    else:
        n_p = len(df_p_filt)
        n_m = len(df_p_filt[df_p_filt['Geschlecht'] == 'M'])
        n_w = len(df_p_filt[df_p_filt['Geschlecht'] == 'W'])
        n_priv = len(df_p_filt[df_p_filt['Versicherungs_Typ'] == 'Privat'])
        n_selbst = len(df_p_filt[df_p_filt['Versicherungs_Typ'] == 'Selbstzahler'])

        setze_kpis([
            ("Patienten gesamt", f"{n_p:,}", "", "violet"),
            ("Maennlich", f"{n_m:,}", f"{n_m/n_p*100:.1f}%" if n_p else "", ""),
            ("Weiblich", f"{n_w:,}", f"{n_w/n_p*100:.1f}%" if n_p else "", "rose"),
            ("Privat-Anteil", f"{n_priv/n_p*100:.1f}%" if n_p else "0%",
             f"{n_priv:,} Privat | {n_selbst:,} Selbstzahler", "green"),
        ])

        # Slider zur Wahl wie viele Versicherungen gezeigt werden
        max_vers = int(df_p_filt['Versicherung'].nunique())
        if max_vers > 1:
            top_n = st.slider(
                "Wie viele Versicherungen anzeigen?",
                min_value=1, max_value=max_vers, value=max_vers,
                help=f"Insgesamt {max_vers} verschiedene Versicherungen. Standard: alle."
            )
        else:
            top_n = max(max_vers, 1)

        c1, c2 = st.columns(2)
        with c1:
            section(f"Patienten pro Versicherung (Top {top_n})")
            counts = df_p_filt['Versicherung'].value_counts().head(top_n)
            df_pie = counts.reset_index()
            df_pie.columns = ['Versicherung', 'Anzahl']
            total = df_pie['Anzahl'].sum() if df_pie['Anzahl'].sum() > 0 else 1
            df_pie['Prozent'] = df_pie['Anzahl'] / total * 100
            df_pie['Label'] = df_pie.apply(lambda r: f"{r['Versicherung']}: {int(r['Anzahl'])} ({r['Prozent']:.1f}%)", axis=1)
            fig = px.pie(df_pie, names='Label', values='Anzahl', hole=0.5, template="plotly_white",
                         color_discrete_sequence=px.colors.qualitative.Set2)
            fig.update_traces(textinfo='none', hovertemplate='%{label}<extra></extra>')
            fig.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=10),
                              legend=dict(orientation='v', font=dict(size=10)))
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            section(f"Anzahl Patienten je Versicherung")
            topn = counts.reset_index()
            topn.columns = ['Versicherung', 'Anzahl']
            chart_h = max(280, top_n * 28)
            fig = px.bar(topn.sort_values('Anzahl'), x='Anzahl', y='Versicherung', orientation='h',
                         template="plotly_white", color='Anzahl', color_continuous_scale='Blues',
                         text='Anzahl')
            fig.update_traces(textposition='outside')
            fig.update_layout(height=chart_h, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)

        # Alterspyramide nach Geschlecht
        section("Alterspyramide (Anzahl Patienten)")
        df_pyr = df_p_filt.dropna(subset=['Altersgruppe']).copy()
        agg = df_pyr.groupby(['Altersgruppe', 'Geschlecht']).size().reset_index(name='Anzahl')
        if not agg.empty:
            order = ['<20', '20-29', '30-39', '40-49', '50-59', '60-69', '70-79', '80+', 'Unbekannt']
            # Nur die Anzahl-Spalte reindexen damit fill_value=0 nicht auf String-Spalten knallt
            pyr_m = (agg[agg['Geschlecht'] == 'M']
                     .set_index('Altersgruppe')['Anzahl'].reindex(order, fill_value=0))
            pyr_w = (agg[agg['Geschlecht'] == 'W']
                     .set_index('Altersgruppe')['Anzahl'].reindex(order, fill_value=0))
            fig = go.Figure()
            fig.add_trace(go.Bar(y=order, x=-pyr_m.values, name='Maennlich',
                                 orientation='h', marker_color='#1E40AF',
                                 text=pyr_m.values, textposition='outside',
                                 hovertemplate='%{y}: %{customdata}<extra></extra>',
                                 customdata=pyr_m.values))
            fig.add_trace(go.Bar(y=order, x=pyr_w.values, name='Weiblich',
                                 orientation='h', marker_color='#F43F5E',
                                 text=pyr_w.values, textposition='outside'))
            fig.update_layout(barmode='relative', template="plotly_white",
                              height=400, xaxis_title="Anzahl Patienten",
                              margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            section("Patienten nach Geschlecht & Versicherungstyp")
            df_gv = df_p_filt.groupby(['Geschlecht', 'Versicherungs_Typ']).size().reset_index(name='Anzahl')
            if not df_gv.empty:
                fig = px.bar(df_gv, x='Geschlecht', y='Anzahl', color='Versicherungs_Typ',
                             template="plotly_white", barmode='group',
                             color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'},
                             text='Anzahl')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("OP-Anteil pro Altersgruppe")
            grp = df_p_filt.groupby('Altersgruppe').agg(
                Patienten=('Anon_ID', 'count'),
                Mit_OP=('Hat_OP', 'sum')
            ).reset_index()
            grp['OP_Quote'] = (grp['Mit_OP'] / grp['Patienten'] * 100).round(1)
            order = ['<20', '20-29', '30-39', '40-49', '50-59', '60-69', '70-79', '80+', 'Unbekannt']
            grp['Altersgruppe'] = pd.Categorical(grp['Altersgruppe'], categories=order, ordered=True)
            grp = grp.sort_values('Altersgruppe')
            fig = px.bar(grp, x='Altersgruppe', y='OP_Quote', template="plotly_white",
                         color='OP_Quote', color_continuous_scale='Oranges', text='OP_Quote')
            fig.update_traces(texttemplate='%{text:.0f}%', textposition='outside')
            fig.update_layout(height=320, showlegend=False, margin=dict(l=10, r=10, t=10, b=10),
                              yaxis_title="OP-Quote (%)")
            st.plotly_chart(fig, use_container_width=True)

        # Wiedervorstellungs-Analyse
        section("Wiedervorstellungen pro Patient nach Versicherungstyp")
        if not df_t_filt.empty:
            wdh_df = df_t_filt.groupby('Anon_ID').size().reset_index(name='Anzahl_Termine')
            wdh_df = wdh_df.merge(df_p_filt[['Anon_ID', 'Versicherungs_Typ']], on='Anon_ID', how='inner')

            def bucket(n):
                if n == 1: return "1 Termin"
                if n == 2: return "2 Termine"
                if n == 3: return "3 Termine"
                if n <= 5: return "4-5 Termine"
                return "6+ Termine"
            wdh_df['Bucket'] = wdh_df['Anzahl_Termine'].apply(bucket)

            c1, c2 = st.columns(2)
            with c1:
                grp_b = wdh_df.groupby(['Bucket', 'Versicherungs_Typ']).size().reset_index(name='Patienten')
                ord_b = ['1 Termin', '2 Termine', '3 Termine', '4-5 Termine', '6+ Termine']
                grp_b['Bucket'] = pd.Categorical(grp_b['Bucket'], categories=ord_b, ordered=True)
                grp_b = grp_b.sort_values('Bucket')
                fig = px.bar(grp_b, x='Bucket', y='Patienten', color='Versicherungs_Typ',
                             template="plotly_white", barmode='group',
                             color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'},
                             text='Patienten')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10),
                                  xaxis_title="Termine pro Patient",
                                  yaxis_title="Anzahl Patienten",
                                  title="Termin-Verteilung")
                st.plotly_chart(fig, use_container_width=True)
            with c2:
                avg_term = wdh_df.groupby('Versicherungs_Typ')['Anzahl_Termine'].mean().reset_index()
                avg_term.columns = ['Versicherungs_Typ', 'Durchschnitt']
                fig = px.bar(avg_term, x='Versicherungs_Typ', y='Durchschnitt',
                             color='Versicherungs_Typ', template="plotly_white",
                             color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'},
                             text=avg_term['Durchschnitt'].round(2))
                fig.update_traces(textposition='outside')
                fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False,
                                  title="Ø Termine pro Patient", yaxis_title="Ø Termine")
                st.plotly_chart(fig, use_container_width=True)


# ============================================================
# TAB 3: ABRECHNUNGS-CONTROLLING
# ============================================================
# Hier kann man pruefen ob Rechnungen an "falschen" Wochentagen erstellt
# wurden (Di/Fr/Sa/So) - eigentlich sollte das nur an Mo/Mi/Do passieren.
with tabs[2]:
    if df_a_filt.empty:
        st.info("Keine Abrechnungen im aktuellen Filter.")
    else:
        rg_gesamt = len(df_a_filt)
        pat_abr = df_a_filt['Anon_ID'].nunique()
        avg_rg = rg_gesamt / pat_abr if pat_abr > 0 else 0
        avg_pos = df_a_filt['Anzahl_Positionen'].mean() if 'Anzahl_Positionen' in df_a_filt.columns else 0

        # Falsche Wochentage: nicht Mo/Mi/Do = Datenfehler
        falsche_tage = df_a_filt[~df_a_filt['Wochentag_Nr'].isin([0, 2, 3])]
        n_falsch = len(falsche_tage)

        setze_kpis([
            ("Generierte Rechnungen", f"{rg_gesamt:,}", "", "green"),
            ("Abgerechnete Patienten", f"{pat_abr:,}", "", ""),
            ("Ø Rechnungen pro Patient", f"{avg_rg:.1f}", "", "amber"),
            ("An falschem Wochentag", f"{n_falsch:,}", "Soll: 0 (nur Mo/Mi/Do)",
             "rose" if n_falsch > 0 else "violet"),
        ])

        section("Rechnungsfrequenz im Zeitverlauf")
        df_v = df_a_filt.groupby('Datum_DT').size().reset_index(name='Rechnungen')
        fig = px.line(df_v, x='Datum_DT', y='Rechnungen', template="plotly_white",
                      color_discrete_sequence=['#10B981'])
        fig.update_traces(fill='tozeroy', line=dict(width=2))
        fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            section("Rechnungen nach Wochentag (Pruefung)")
            # Rote Markierung fuer falsche Tage
            df_wt = df_a_filt.groupby('Wochentag_Nr').size().reset_index(name='Anzahl')
            df_wt['Wochentag'] = df_wt['Wochentag_Nr'].map(WT_KURZ)
            df_wt['Wochentag'] = pd.Categorical(df_wt['Wochentag'], categories=WT_ORD, ordered=True)
            df_wt = df_wt.sort_values('Wochentag')
            df_wt['Korrekt'] = df_wt['Wochentag_Nr'].isin([0, 2, 3]).map({True: 'Korrekt (Mo/Mi/Do)',
                                                                         False: 'Falsch'})
            fig = px.bar(df_wt, x='Wochentag', y='Anzahl', color='Korrekt',
                         template="plotly_white",
                         color_discrete_map={'Korrekt (Mo/Mi/Do)': '#10B981', 'Falsch': '#EF4444'},
                         text='Anzahl')
            fig.update_traces(textposition='outside')
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                              yaxis_title="Anzahl Rechnungen")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("Rechnungen nach Versicherungstyp")
            df_t2 = df_a_filt.groupby('Versicherungs_Typ').size().reset_index(name='Anzahl')
            if not df_t2.empty:
                fig = px.bar(df_t2, x='Versicherungs_Typ', y='Anzahl', template="plotly_white",
                             color='Versicherungs_Typ',
                             color_discrete_map={'Privat': '#1E40AF', 'Selbstzahler': '#10B981'},
                             text='Anzahl')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        section("Monatliche Rechnungsentwicklung")
        df_mon = df_a_filt.groupby(pd.Grouper(key='Datum_DT', freq='ME')).size().reset_index(name='Rechnungen')
        if not df_mon.empty:
            fig = px.bar(df_mon, x='Datum_DT', y='Rechnungen', template="plotly_white",
                         color='Rechnungen', color_continuous_scale='Greens', text='Rechnungen')
            fig.update_traces(textposition='outside')
            fig.update_layout(height=320, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)

        # Liste der Rechnungen mit Wochentag - zum Pruefen
        section("Rechnungs-Liste (anonym, mit Wochentag)")
        if n_falsch > 0:
            st.markdown(
                f"<div class='warn-box'><b>{n_falsch} Rechnung(en)</b> wurde(n) an einem falschen Wochentag erstellt (nicht Mo/Mi/Do). "
                "Die Liste unten kann zur Pruefung gefiltert werden.</div>",
                unsafe_allow_html=True
            )

        # Default: nur die "falschen" Wochentage zeigen - das ist der Sinn der Pruef-Liste
        nur_falsch = st.checkbox("Nur Rechnungen an falschen Wochentagen anzeigen (Di/Fr/Sa/So)",
                                 value=True)
        df_liste = df_a_filt.copy()
        df_liste['Wochentag'] = df_liste['Wochentag_Nr'].map(WT_DE)
        if nur_falsch:
            df_liste = df_liste[~df_liste['Wochentag_Nr'].isin([0, 2, 3])]
        anzeige = [c for c in ['Datum', 'Wochentag', 'Anzahl_Positionen', 'Versicherungs_Typ',
                               'Versicherung', 'Geschlecht', 'Alter']
                   if c in df_liste.columns]
        st.dataframe(
            df_liste.sort_values('Datum_DT', ascending=True)[anzeige],
            use_container_width=True, height=380, hide_index=True
        )


# ============================================================
# TAB 4: BIOMETRIE
# ============================================================
# Wertet die biometrischen Daten (Alter, BMI, Groesse, Gewicht) aus.
# Die Patienten kommen nur, wenn sie im Zeitraum aktiv waren.
with tabs[3]:
    if df_p_filt.empty:
        st.info("Keine Patienten im aktuellen Zeitraum mit diesen Filtern.")
    else:
        avg_alt = df_p_filt['Alter'].mean(skipna=True)
        avg_bmi = df_p_filt['BMI'].mean(skipna=True)
        avg_h = df_p_filt['Groesse_cm'].mean(skipna=True)
        avg_w = df_p_filt['Gewicht_kg'].mean(skipna=True)

        setze_kpis([
            ("Ø Alter", f"{avg_alt:.1f}" if pd.notna(avg_alt) else "-", "", "violet"),
            ("Ø BMI", f"{avg_bmi:.1f}" if pd.notna(avg_bmi) else "-", "", "amber"),
            ("Ø Groesse", f"{avg_h:.0f} cm" if pd.notna(avg_h) else "-", "", ""),
            ("Ø Gewicht", f"{avg_w:.0f} kg" if pd.notna(avg_w) else "-", "", "green"),
        ])

        c1, c2 = st.columns(2)
        with c1:
            section("Altersverteilung")
            df_alt = df_p_filt.dropna(subset=['Alter'])
            if not df_alt.empty:
                fig = px.histogram(df_alt, x="Alter", nbins=40, template="plotly_white",
                                   color_discrete_sequence=['#3B82F6'])
                fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("BMI-Kategorien (WHO)")
            df_bk = df_p_filt[df_p_filt['BMI_Kategorie'] != 'Unbekannt']
            if not df_bk.empty:
                cnts = df_bk['BMI_Kategorie'].value_counts().reset_index()
                cnts.columns = ['Kategorie', 'Anzahl']
                order = ['Untergewicht', 'Normal', 'Uebergewicht',
                         'Adipositas I', 'Adipositas II', 'Adipositas III']
                cnts['Kategorie'] = pd.Categorical(cnts['Kategorie'], categories=order, ordered=True)
                cnts = cnts.sort_values('Kategorie')
                farb = {'Untergewicht': '#60A5FA', 'Normal': '#10B981',
                        'Uebergewicht': '#FBBF24', 'Adipositas I': '#F97316',
                        'Adipositas II': '#EF4444', 'Adipositas III': '#B91C1C'}
                fig = px.bar(cnts, x='Kategorie', y='Anzahl', template="plotly_white",
                             color='Kategorie', color_discrete_map=farb, text='Anzahl')
                fig.update_traces(textposition='outside')
                fig.update_layout(height=340, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            section("Alter vs. BMI (nach Geschlecht)")
            df_b = df_p_filt.dropna(subset=['BMI', 'Alter'])
            if len(df_b) > 2:
                # Helle Punkte + dunkle Trendlinie - so dominiert der Trend in der Optik
                punkt_hell = {'M': '#93C5FD', 'W': '#FCA5A5'}
                linie_dunkel = {'M': '#1E40AF', 'W': '#BE123C'}
                try:
                    fig = px.scatter(df_b, x="Alter", y="BMI", color="Geschlecht",
                                     trendline="ols", template="plotly_white",
                                     color_discrete_map=punkt_hell)
                    for trace in fig.data:
                        if trace.mode == 'lines':
                            g = trace.legendgroup
                            if g in linie_dunkel:
                                trace.line.color = linie_dunkel[g]
                                trace.line.width = 3
                except Exception:
                    fig = px.scatter(df_b, x="Alter", y="BMI", color="Geschlecht",
                                     template="plotly_white",
                                     color_discrete_map=punkt_hell)
                # Punkte kleiner und transparenter machen
                fig.update_traces(selector=dict(mode='markers'),
                                  marker=dict(size=6, opacity=0.4, line=dict(width=0)))
                # BMI-Zonen einfaerben (WHO)
                fig.add_hrect(y0=18.5, y1=25, fillcolor="#10B981", opacity=0.07, line_width=0)
                fig.add_hrect(y0=25, y1=30, fillcolor="#FBBF24", opacity=0.07, line_width=0)
                bmi_max = df_b['BMI'].max()
                if bmi_max > 30:
                    fig.add_hrect(y0=30, y1=bmi_max, fillcolor="#EF4444", opacity=0.07, line_width=0)
                fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("Groesse vs. Gewicht")
            df_gw = df_p_filt.dropna(subset=['Groesse_cm', 'Gewicht_kg'])
            if not df_gw.empty:
                # Helle Punkte mit Transparenz - macht Cluster und Trends besser sichtbar
                fig = px.scatter(df_gw, x='Groesse_cm', y='Gewicht_kg', color='Geschlecht',
                                 template="plotly_white",
                                 color_discrete_map={'M': '#93C5FD', 'W': '#FCA5A5'})
                fig.update_traces(marker=dict(size=6, opacity=0.4, line=dict(width=0)))
                fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            section("Groesse Verteilung")
            df_g = df_p_filt.dropna(subset=['Groesse_cm'])
            if not df_g.empty:
                fig = px.histogram(df_g, x="Groesse_cm", nbins=30, template="plotly_white",
                                   color_discrete_sequence=['#6366F1'])
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
        with c2:
            section("Gewicht Verteilung")
            df_w = df_p_filt.dropna(subset=['Gewicht_kg'])
            if not df_w.empty:
                fig = px.histogram(df_w, x="Gewicht_kg", nbins=30, template="plotly_white",
                                   color_discrete_sequence=['#F59E0B'])
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        section("BMI-Verteilung nach Geschlecht (Boxplot)")
        df_bg = df_p_filt.dropna(subset=['BMI', 'Geschlecht'])
        if not df_bg.empty:
            fig = px.box(df_bg, x='Geschlecht', y='BMI', template="plotly_white",
                         color='Geschlecht',
                         color_discrete_map={'M': '#1E40AF', 'W': '#F43F5E'}, points='outliers')
            fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)


# ============================================================
# TAB 5: OP-MANAGEMENT
# ============================================================
# OPs sind in der Praxis nur Di und Fr - Clean.py filtert das schon raus.
# Hier sehen wir nur Di/Fr-OPs mit ASK, TEP oder Oberflaeche.
with tabs[4]:
    st.markdown(
        "<div class='info-box'>"
        "OP-Termine aus Google Calendar. <b>OP-Tage:</b> Dienstag (Gesetzlich), Freitag (Privat - "
        "ausser Zuzahlung). Vorgespraeche an OP-Tagen zaehlen als OP-Termine. T2-Verknuepfung erfolgt "
        "ueber Geburtsdatum + Name (lenient)."
        "</div>",
        unsafe_allow_html=True
    )

    if df_ops_filt.empty:
        st.warning("Keine OP-Daten im aktuellen Zeitraum.")
    else:
        # Filter (Default: nur "OP Termin", nicht Abgesagt)
        fc1, fc2, fc3, fc4 = st.columns(4)
        with fc1:
            klassen = ["OP Termin", "Abgesagt"]
            sel_klasse = st.multiselect("Termin-Klasse", klassen, default=["OP Termin"],
                                         help="Default: nur OP-Termine. Abgesagte separat anzeigen.")
        with fc2:
            op_arten = sorted(df_ops_filt['OP_Art'].dropna().unique().tolist())
            sel_op = st.multiselect("OP-Art", op_arten, default=op_arten)
        with fc3:
            kassen = sorted(df_ops_filt['Kassenart_Cal'].dropna().unique().tolist())
            sel_kasse = st.multiselect("Kassenart", kassen, default=kassen)
        with fc4:
            sel_match = st.selectbox("T2-Verknuepfung",
                                     ["Alle", "Nur mit T2-Match", "Nur ohne T2-Match"])

        df_op = df_ops_filt[
            df_ops_filt['Termin_Klasse'].isin(sel_klasse)
            & df_ops_filt['OP_Art'].isin(sel_op)
            & df_ops_filt['Kassenart_Cal'].isin(sel_kasse)
        ].copy()
        if sel_match == "Nur mit T2-Match":
            df_op = df_op[df_op['T2_Match'] == True]
        elif sel_match == "Nur ohne T2-Match":
            df_op = df_op[df_op['T2_Match'] == False]

        if df_op.empty:
            st.info("Keine Eintraege fuer diese Filter.")
        else:
            # KPIs zaehlen nur OP-Termine - Abgesagte werden separat ausgewiesen
            df_op_termin = df_op[df_op['Termin_Klasse'] == "OP Termin"]
            df_op_abg = df_op[df_op['Termin_Klasse'] == "Abgesagt"]

            n_termine = len(df_op_termin)
            n_ask = len(df_op_termin[df_op_termin['OP_Art'] == 'ASK'])
            n_tep = len(df_op_termin[df_op_termin['OP_Art'] == 'TEP'])
            n_obf = len(df_op_termin[df_op_termin['OP_Art'] == 'Oberflaeche'])
            n_abgesagt = len(df_op_abg)
            n_match = int(df_op_termin['T2_Match'].sum()) if not df_op_termin.empty else 0

            setze_kpis([
                ("OP-Termine", f"{n_termine:,}",
                 f"+ {n_abgesagt} abgesagt | {n_match} mit T2-Patient", "violet"),
                ("ASK", f"{n_ask:,}",
                 f"{n_ask/n_termine*100:.1f}%" if n_termine else "", "green"),
                ("TEP", f"{n_tep:,}",
                 f"{n_tep/n_termine*100:.1f}%" if n_termine else "", ""),
                ("Oberflaechenersatz", f"{n_obf:,}",
                 f"{n_obf/n_termine*100:.1f}%" if n_termine else "", "amber"),
            ])

            # Charts verwenden nur OP-Termine, nicht abgesagte
            if df_op_termin.empty:
                st.info("Keine OP-Termine in dieser Filterung (nur Abgesagte).")
            else:
                c1, c2 = st.columns(2)
                with c1:
                    section("OP-Verteilung nach Typ")
                    op_counts = df_op_termin.groupby('OP_Art').size().reset_index(name='Anzahl')
                    fig = px.pie(op_counts, names='OP_Art', values='Anzahl', hole=0.55,
                                 template="plotly_white", color='OP_Art',
                                 color_discrete_map={'ASK': '#10B981', 'TEP': '#3B82F6',
                                                     'Oberflaeche': '#F59E0B'})
                    fig.update_traces(textposition='inside', textinfo='value+percent')
                    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                    st.plotly_chart(fig, use_container_width=True)
                with c2:
                    section("OP-Termine nach Kassenart")
                    df_k = df_op_termin.groupby('Kassenart_Cal').size().reset_index(name='Anzahl').sort_values('Anzahl')
                    if not df_k.empty:
                        fig = px.bar(df_k, x='Anzahl', y='Kassenart_Cal', orientation='h',
                                     template="plotly_white", color='Kassenart_Cal',
                                     color_discrete_map={'Gesetzlich': '#3B82F6', 'Privat': '#1E40AF',
                                                         'Unbekannt': '#94A3B8'},
                                     text='Anzahl')
                        fig.update_traces(textposition='outside')
                        fig.update_layout(height=340, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
                        st.plotly_chart(fig, use_container_width=True)

                section("OPs im Zeitverlauf (monatlich, gestapelt nach OP-Art)")
                df_ts = df_op_termin.groupby(
                    [pd.Grouper(key='Datum_DT', freq='ME'), 'OP_Art']).size().reset_index(name='Anzahl')
                if not df_ts.empty:
                    fig = px.bar(df_ts, x='Datum_DT', y='Anzahl', color='OP_Art', template="plotly_white",
                                 color_discrete_map={'ASK': '#10B981', 'TEP': '#3B82F6',
                                                     'Oberflaeche': '#F59E0B'},
                                 text='Anzahl')
                    fig.update_traces(textposition='inside')
                    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), barmode='stack')
                    st.plotly_chart(fig, use_container_width=True)

                c1, c2 = st.columns(2)
                with c1:
                    section("OP-Art x Kassenart")
                    df_kv = df_op_termin.groupby(['OP_Art', 'Kassenart_Cal']).size().reset_index(name='Anzahl')
                    if not df_kv.empty:
                        fig = px.bar(df_kv, x='OP_Art', y='Anzahl', color='Kassenart_Cal',
                                     template="plotly_white", barmode='group',
                                     color_discrete_map={'Gesetzlich': '#3B82F6', 'Privat': '#1E40AF',
                                                         'Unbekannt': '#94A3B8'},
                                     text='Anzahl')
                        fig.update_traces(textposition='outside')
                        fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
                        st.plotly_chart(fig, use_container_width=True)
                with c2:
                    section("OP-Termine nach Wochentag")
                    df_wt = df_op_termin.groupby('Wochentag').size().reset_index(name='Anzahl')
                    fig = px.bar(df_wt, x='Wochentag', y='Anzahl', template="plotly_white",
                                 color='Anzahl', color_continuous_scale='Purples', text='Anzahl')
                    fig.update_traces(textposition='outside')
                    fig.update_layout(height=340, showlegend=False, margin=dict(l=10, r=10, t=10, b=10),
                                      xaxis_title="Wochentag")
                    st.plotly_chart(fig, use_container_width=True)

                # Patienten-Profil (nur T2-verknuepfte)
                df_op_m = df_op_termin[df_op_termin['T2_Match'] == True].copy()
                if not df_op_m.empty:
                    section("Profile der OP-Patienten (T2-verknuepft)")
                    c1, c2 = st.columns(2)
                    with c1:
                        df_alt = df_op_m.dropna(subset=['Alter'])
                        if not df_alt.empty:
                            fig = px.histogram(df_alt, x='Alter', color='OP_Art', barmode='overlay',
                                               template="plotly_white", nbins=25,
                                               color_discrete_map={'ASK': '#10B981', 'TEP': '#3B82F6',
                                                                   'Oberflaeche': '#F59E0B'})
                            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                                              title="Altersverteilung nach OP-Art")
                            st.plotly_chart(fig, use_container_width=True)
                    with c2:
                        df_bmi = df_op_m.dropna(subset=['BMI'])
                        if not df_bmi.empty:
                            fig = px.box(df_bmi, x='OP_Art', y='BMI', color='OP_Art',
                                         template="plotly_white",
                                         color_discrete_map={'ASK': '#10B981', 'TEP': '#3B82F6',
                                                             'Oberflaeche': '#F59E0B'},
                                         points='outliers')
                            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                                              title="BMI nach OP-Art", showlegend=False)
                            st.plotly_chart(fig, use_container_width=True)

            # OP-Liste: aufsteigend nach Datum (alte zuerst), mit Wochentag, ohne IDs
            section("OP-Liste (aufsteigend nach Datum, mit Wochentag)")
            df_liste = df_op.sort_values('Datum_DT', ascending=True).copy()
            df_liste = df_liste.rename(columns={'Kassenart_Cal': 'Kassenart'})
            anzeige = [c for c in ['OP_Datum', 'Wochentag', 'OP_Art', 'Termin_Klasse', 'Status',
                                   'Kassenart', 'T2_Match', 'Match_Strategie',
                                   'Geschlecht', 'Alter', 'BMI', 'Versicherung']
                       if c in df_liste.columns]
            st.dataframe(df_liste[anzeige], use_container_width=True, height=420, hide_index=True)
