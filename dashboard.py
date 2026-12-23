import streamlit as st
import requests
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Analisi Climatica - Monterotondo/Fonte di Papa", layout="wide")

st.title("🌡️ Analisi del Cambiamento Climatico - Monterotondo/Fonte di Papa (RM)")
st.markdown("> **Dopo aver realizzato un database con i dati meteorologici dal 1999 ad ottobre 2026, sono state elaborate alcune analisi.**")
st.markdown("> I dati sono stati estratti da open-meteo.com e salvati in un database MySQL ospitato su TiDB Cloud. L'analisi è stata effettuata tramite un'API REST sviluppata in FastAPI, che esegue query SQL e calcoli statistici sui dati storici.")

API_BASE_URL = "https://analisi-meteo.onrender.com"  # Modifica se stai testando in localhost

mesi_dict = {
    1: "Gennaio", 2: "Febbraio", 3: "Marzo",
    4: "Aprile", 5: "Maggio", 6: "Giugno",
    7: "Luglio", 8: "Agosto", 9: "Settembre",
    10: "Ottobre", 11: "Novembre", 12: "Dicembre",
}

@st.cache_data(ttl=3600)  # Memorizza i calcoli per un'ora per velocizzare il caricamento
def ottieni_analisi_climatiche():
    try:
        risposta = requests.get(f"{API_BASE_URL}/api/analytics/trend-termici", timeout=30)
        if risposta.status_code == 200:
            return risposta.json()
        return None
    except requests.RequestException:
        return None


dati = ottieni_analisi_climatiche()

if dati:
    df_mensile = pd.DataFrame(dati.get("anomalie_mensili", []))
    df_annuale = pd.DataFrame(dati.get("trend_annuale", []))
    medie_2024_raw = dati.get("medie_2024") or []
    medie_raw = dati.get("medie_mensili") or dati.get("statistiche_mensili") or []

    # --- SEZIONE 1: ANOMALIE TERMICHE GLOBALI ---
    st.header("1. Anomalie Termiche Mensili")

    st.markdown("Visualizzazione dello scostamento termico di ciascun mese rispetto alla sua media storica globale calcolata dal 1999 al 2020.")
    st.markdown("Elaborazione e calcolo degli indici climatici basati sulle rilevazioni a 2m di altezza.")
    st.markdown("La tabella mostra i valori mensili di riferimento da Gennaio a Dicembre, mentre il grafico mostra le anomalie di temperatura per ogni mese/anno.")

    # Tabella delle temperature mensili (Gennaio - Dicembre)
    if medie_raw:
        df_tabella = pd.DataFrame(medie_raw)
        df_tabella["mese"] = pd.to_numeric(df_tabella["mese"], errors="coerce")
        df_tabella = (
            df_tabella.set_index("mese")
            .reindex(range(1, 13))
            .reset_index()
        )
        df_tabella["Mese"] = df_tabella["mese"].map(mesi_dict)
        df_tabella = df_tabella.rename(
            columns={
                "temp_media": "Temperatura Media",
                "temp_max": "Temperatura Massima",
                "temp_min": "Temperatura Minima",
            }
        )

        colonne_finali = [
            "Mese",
            "Temperatura Media",
            "Temperatura Massima",
            "Temperatura Minima",
        ]
        df_tabella = df_tabella[colonne_finali]

        st.dataframe(
            df_tabella,
            width=None,
            height=450,
            hide_index=True,
            use_container_width=False,
            column_config={
                "Mese": st.column_config.TextColumn("Mese", help="Mese dell'anno di riferimento"),
                "Temperatura Media": st.column_config.NumberColumn("Temperatura Media", format="%.2f °C"),
                "Temperatura Massima": st.column_config.NumberColumn("Temperatura Massima", format="%.2f °C"),
                "Temperatura Minima": st.column_config.NumberColumn("Temperatura Minima", format="%.2f °C"),
            },
        )
    else:
        st.info("Nessun dato mensile disponibile per la tabella.")

    # Temperature medie, massime e minime mensili per gli anni dal 2024 al 2026
    st.subheader("Medie Mensili 2024–2026")
    st.caption("Confronto dei valori medi mensili per anno (2024–2026) e mese (Gennaio–Dicembre).")

    if medie_2024_raw:
        df_2024 = pd.DataFrame(medie_2024_raw)

        # Normalizza anno e mese come interi e scarta eventuali righe non valide
        df_2024["anno"] = pd.to_numeric(df_2024["anno"], errors="coerce")
        df_2024["mese"] = pd.to_numeric(df_2024["mese"], errors="coerce")
        df_2024 = df_2024.dropna(subset=["anno", "mese"]).copy()
        df_2024["anno"] = df_2024["anno"].astype(int)
        df_2024["mese"] = df_2024["mese"].astype(int)

        anni = [2024, 2025, 2026]
        df_2024 = df_2024[df_2024["anno"].isin(anni)]
        griglia = pd.MultiIndex.from_product([anni, range(1, 13)], names=["anno", "mese"])
        df_2024 = (
            df_2024.drop_duplicates(subset=["anno", "mese"])
            .set_index(["anno", "mese"])
            .reindex(griglia)
            .reset_index()
        )
        df_2024["Mese"] = df_2024["mese"].map(mesi_dict)

        # Converte le metriche in numerico per ordinamento e formattazione
        for col in ("temp_media", "temp_max", "temp_min"):
            if col in df_2024.columns:
                df_2024[col] = pd.to_numeric(df_2024[col], errors="coerce")

        # Rinomina e ordina le colonne nell'ordine richiesto
        df_2024 = df_2024.rename(
            columns={
                "anno": "Anno",
                "temp_media": "Temperatura Media",
                "temp_max": "Temperatura Massima",
                "temp_min": "Temperatura Minima",
            }
        )

        colonne_anno = ["Mese", "Temperatura Media", "Temperatura Massima", "Temperatura Minima"]
        colonne_visibili = [c for c in colonne_anno if c in df_2024.columns]

        colonne_ui = st.columns(3, gap="medium")
        for col_ui, anno in zip(colonne_ui, anni):
            with col_ui:
                st.markdown(f"**Anno {anno}**")
                df_anno = df_2024[df_2024["Anno"] == anno][colonne_visibili]

                st.dataframe(
                    df_anno,
                    height=450,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "Mese": st.column_config.TextColumn("Mese", help=f"Mese del {anno}"),
                        "Temperatura Media": st.column_config.NumberColumn("Media", format="%.2f °C"),
                        "Temperatura Massima": st.column_config.NumberColumn("Max", format="%.2f °C"),
                        "Temperatura Minima": st.column_config.NumberColumn("Min", format="%.2f °C"),
                    },
                )
    else:
        st.info("Nessun dato disponibile per le medie mensili 2024–2026.")

    # Grafico a barre delle anomalie mensili nel tempo
    if not df_mensile.empty and {"anno", "anomalia"}.issubset(df_mensile.columns):
        df_plot = df_mensile.copy()
        df_plot["anno"] = pd.to_numeric(df_plot["anno"], errors="coerce")
        df_plot = df_plot[df_plot["anno"] >= 1990].copy()
        df_plot["anno"] = df_plot["anno"].astype(int)
        if "mese" in df_plot.columns:
            df_plot["mese_nome"] = pd.to_numeric(df_plot["mese"], errors="coerce").map(mesi_dict)

        fig_anomalie = px.bar(
            df_plot,
            x="anno",
            y="anomalia",
            color="anomalia",
            color_continuous_scale=px.colors.sequential.Bluered,
            color_continuous_midpoint=0,
            hover_data=["mese_nome"] if "mese_nome" in df_plot.columns else None,
            title="Anomalie di Temperatura per Mese/Anno (Rosso = Più caldo della norma, Blu = Più freddo)",
            labels={"anomalia": "Anomalia (°C)", "anno": "Anno", "mese_nome": "Mese"},
            template="plotly_dark",
        )
        st.plotly_chart(fig_anomalie, use_container_width=True)
    else:
        st.info("Dati di anomalie mensili non ancora disponibili dall'API.")

    st.markdown("Una rapida lettura della tabella e del grafico mostra che, ad esempio, per il mese di gennaio, la temperatura media registrata nel periodo dal 1999 al 2020 è di 6,32 °C.")
    st.markdown("Esaminando più attentamente il 2025, penultima barra, si possono notare due aree rosse più estese. In particolare, la temperatura media di gennaio 2025 è stata di 9,23 °C, rispetto alla media storica di 6,32 °C, ovvero 2,93 °C in più.")
    st.markdown("In generale sul grafico si nota un aumento dei quarati rossi, mesi con valori più caldi della norma a partire dal 2000. Questo indica un trend di riscaldamento climatico nel tempo.")

    # --- SEZIONE 2: METRICHE ANNUALI AGGREGATE ---

else:
    st.error("Impossibile caricare i dati analitici. Assicurati che l'API sia online e che il database contenga i record.")

st.markdown("---")
st.markdown(
    "Dati meteo forniti da [Open-Meteo.com](https://open-meteo.com) (Licenza [CC BY 4.0](https://creativecommons.org))."
)