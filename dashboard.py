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
    medie_raw = dati.get("medie_mensili") or dati.get("statistiche_mensili") or []

    # --- SEZIONE 1: ANOMALIE TERMICHE GLOBALI ---
    st.header("1. Anomalie Termiche Mensili")

    st.markdown("Visualizzazione dello scostamento termico di ciascun mese rispetto alla sua media storica globale.")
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
            hide_index=True,
            use_container_width=True,
            column_config={
                "Mese": st.column_config.TextColumn("Mese", help="Mese dell'anno di riferimento"),
                "Temperatura Media": st.column_config.NumberColumn("Temperatura Media", format="%.2f °C"),
                "Temperatura Massima": st.column_config.NumberColumn("Temperatura Massima", format="%.2f °C"),
                "Temperatura Minima": st.column_config.NumberColumn("Temperatura Minima", format="%.2f °C"),
            },
        )
    else:
        st.info("Nessun dato mensile disponibile per la tabella.")

    # Grafico a barre delle anomalie nel tempo
    if not df_mensile.empty and {"anno", "anomalia"}.issubset(df_mensile.columns):
        fig_anomalie = px.bar(
            df_mensile,
            x="anno",
            y="anomalia",
            color="anomalia",
            color_continuous_scale=px.colors.sequential.Bluered,
            hover_data=["mese"] if "mese" in df_mensile.columns else None,
            title="Anomalie di Temperatura per Mese/Anno (Rosso = Più caldo della norma, Blu = Più freddo)",
            labels={"anomalia": "Anomalia (°C)", "anno": "Anno", "mese": "Mese"},
            template="plotly_dark",
        )
        st.plotly_chart(fig_anomalie, use_container_width=True)

        st.markdown("Una rapida lettura del grafico mostra che, ad esempio, per il mese di gennaio (Mese = 1), la temperatura media registrata nel periodo dal 2000 al 2026 è di 6,64 °C.")
        st.markdown("Esaminando più attentamente il 2025, si possono notare due aree rosse più estese. In particolare, la temperatura media di gennaio è stata di 9,23 °C, ovvero 2,59 °C in più rispetto alla media storica di 6,64 °C.")
    else:
        st.info("Dati di anomalie mensili non ancora disponibili dall'API.")

    # --- SEZIONE 2: METRICHE ANNUALI AGGREGATE ---
    st.header("2. Trend ed Eventi Termici Estremi")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Notti Tropicali per Anno")
        st.markdown("Numero di giorni all'anno in cui la temperatura minima non è scesa sotto i 20°C.")
        if not df_annuale.empty and {"anno", "notti_tropicali"}.issubset(df_annuale.columns):
            fig_notti = px.line(
                df_annuale,
                x="anno",
                y="notti_tropicali",
                markers=True,
                template="plotly_dark",
                labels={"notti_tropicali": "Numero di notti", "anno": "Anno"},
            )
            st.plotly_chart(fig_notti, use_container_width=True)
        else:
            st.info("Nessun dato annuale per le notti tropicali.")

    with col2:
        st.subheader("Giorni di Gelata per Anno")
        st.markdown("Numero di giorni all'anno in cui la temperatura minima è scesa sotto lo 0°C.")
        if not df_annuale.empty and {"anno", "giorni_gelata"}.issubset(df_annuale.columns):
            fig_gelate = px.bar(
                df_annuale,
                x="anno",
                y="giorni_gelata",
                template="plotly_dark",
                color="giorni_gelata",
                color_continuous_scale=px.colors.sequential.Blues,
                labels={"giorni_gelata": "Giorni sotto zero", "anno": "Anno"},
            )
            st.plotly_chart(fig_gelate, use_container_width=True)
        else:
            st.info("Nessun dato annuale per i giorni di gelata.")

    # --- SEZIONE 3: CLIMATOLOGIA DELLE PRECIPITAZIONI E SICCITÀ ---
    st.header("3. Climatologia delle Precipitazioni e Siccità")
    st.markdown("Analisi dell'andamento delle piogge, degli eventi estremi e dei periodi di siccità prolungata.")

    df_pioggia = pd.DataFrame(dati.get("precipitazioni_annuali", []))

    if not df_pioggia.empty:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Pioggia Cumulata Annua")
            st.markdown("Totale millimetri di pioggia registrati ogni anno.")
            fig_pioggia = px.bar(
                df_pioggia,
                x="anno",
                y="pioggia_totale",
                template="plotly_dark",
                color="pioggia_totale",
                color_continuous_scale=px.colors.sequential.Blues,
                labels={"pioggia_totale": "Pioggia Totale (mm)", "anno": "Anno"},
            )
            st.plotly_chart(fig_pioggia, use_container_width=True)

        with col2:
            st.subheader("Massimi Giorni Secchi Consecutivi (Dry Spells)")
            st.markdown("Indicatore di siccità: massimo numero di giorni consecutivi senza pioggia all'anno.")
            fig_secchi = px.line(
                df_pioggia,
                x="anno",
                y="max_giorni_secchi",
                markers=True,
                template="plotly_dark",
                labels={"max_giorni_secchi": "Giorni consecutivi senza pioggia", "anno": "Anno"},
                color_discrete_sequence=["#FFA15A"],
            )
            st.plotly_chart(fig_secchi, use_container_width=True)

        st.subheader("Indice di Intensità delle Precipitazioni")
        st.markdown("Rapporto tra pioggia totale e giorni piovosi: evidenzia se la pioggia si concentra in eventi violenti.")
        fig_intensita = px.line(
            df_pioggia,
            x="anno",
            y="intensita_media",
            markers=True,
            template="plotly_dark",
            labels={"intensita_media": "Intensità media (mm/giorno piovoso)", "anno": "Anno"},
            color_discrete_sequence=["#00CC96"],
        )
        st.plotly_chart(fig_intensita, use_container_width=True)
    else:
        st.info("Nessun dato annuale sulle precipitazioni disponibile.")

else:
    st.error("Impossibile caricare i dati analitici. Assicurati che l'API sia online e che il database contenga i record.")

st.markdown("---")
st.markdown(
    "Dati meteo forniti da [Open-Meteo.com](https://open-meteo.com) (Licenza [CC BY 4.0](https://creativecommons.org))."
)