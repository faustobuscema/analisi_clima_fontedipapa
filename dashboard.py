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

        # Filtra il range richiesto e costruisce la griglia completa anno (2024-2026) x mese (1-12)
        df_2024 = df_2024[df_2024["anno"].between(2024, 2026)]
        griglia = pd.MultiIndex.from_product(
            [[2024, 2025, 2026], range(1, 13)],
            names=["anno", "mese"],
        )
        df_2024 = (
            df_2024.drop_duplicates(subset=["anno", "mese"])
            .set_index(["anno", "mese"])
            .reindex(griglia)
            .reset_index()
        )

        # Etichetta testuale del mese in italiano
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

        colonne_2024 = [
            "Mese",
            "Anno",
            "Temperatura Media",
            "Temperatura Massima",
            "Temperatura Minima",
        ]
        df_2024 = df_2024[[c for c in colonne_2024 if c in df_2024.columns]]

<<<<<<< HEAD
        st.dataframe(
            df_2024,
            width=None,
            height=1348,
            hide_index=True,
            use_container_width=False,
            column_config={
                "Mese": st.column_config.TextColumn("Mese", help="Mese dell'anno"),
                "Anno": st.column_config.NumberColumn("Anno", format="%d"),
                "Temperatura Media": st.column_config.NumberColumn("Temperatura Media", format="%.2f °C"),
                "Temperatura Massima": st.column_config.NumberColumn("Temperatura Massima", format="%.2f °C"),
                "Temperatura Minima": st.column_config.NumberColumn("Temperatura Minima", format="%.2f °C"),
            },
        )
    else:
        st.info("Nessun dato disponibile per le medie mensili 2024–2026.")

    # Grafico a barre delle anomalie mensili nel tempo
=======
    st.dataframe(
        df_2024,
        width=None,
        height= 1348,
        hide_index=True,
        use_container_width=False,
        column_config={
            "Mese": st.column_config.TextColumn("Mese", help="Mese dell'anno"),
            "Anno": st.column_config.NumberColumn("Anno", format="%d"),
            "Temperatura Media": st.column_config.NumberColumn("Temperatura Media", format="%.2f °C"),
            "Temperatura Massima": st.column_config.NumberColumn("Temperatura Massima", format="%.2f °C"),
            "Temperatura Minima": st.column_config.NumberColumn("Temperatura Minima", format="%.2f °C"),
        },
    )
else:
    st.info("Nessun dato disponibile per le medie mensili 2024–2026.")
    
    # Grafico a dispersione/linee delle anomalie nel tempo
>>>>>>> e97e7de5ff12971d5fa3de321ab18b076b86a90e
    if not df_mensile.empty and {"anno", "anomalia"}.issubset(df_mensile.columns):
        df_plot = df_mensile.copy()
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

    st.markdown("Una rapida lettura della tabella e del grafico mostra che, ad esempio, per il mese di gennaio (Mese = 1), la temperatura media registrata nel periodo dal 1999 al 2020 è di 6,32 °C.")
    st.markdown("Esaminando più attentamente il 2025, penultima barra, si possono notare due aree rosse più estese. In particolare, la temperatura media di gennaio è stata di 9,23 °C, ovvero 2,91 °C in più rispetto alla media storica di 6,32 °C.")

    # --- SEZIONE 2: METRICHE ANNUALI AGGREGATE ---

else:
    st.error("Impossibile caricare i dati analitici. Assicurati che l'API sia online e che il database contenga i record.")

st.markdown("---")
st.markdown(
    "Dati meteo forniti da [Open-Meteo.com](https://open-meteo.com) (Licenza [CC BY 4.0](https://creativecommons.org))."
)