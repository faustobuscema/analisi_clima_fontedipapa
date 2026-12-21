import pandas as pd
from sqlalchemy import Engine, text

  ## Tabella clima_normale_mensile
  ## Calcola, la temperatura media di ciascuno dei 22 mesi di luglio nell'intervallo 1999-2020
  ## e poi fa la media di questi 22 valori per Luglio ottieni norm_t_media (es. 24,8 °C).


def get_termici_analytics(engine: Engine):
    """Mostra per il Trend Termico e Cambiamento Climatico (1999-2020)."""
    # 1. Estraiamo solo i dati strettamente necessari per ottimizzare le performance
    query = text(
        """
        SELECT 
        `mese`,
        `norm_t_media` AS temp_media,
        `norm_t_max` AS temp_max,
        `norm_t_min` AS temp_min,
        `norm_escursione`,
        `norm_pioggia_mm`,
        `norm_giorni_piovosi`,
        `norm_notti_tropicali`,
        `norm_giorni_gelo`,
        `norm_giorni_caldi_30`,
        `norm_pressione_msl`,
        `norm_suolo_profondo`
        FROM clima_normale_mensile
        order by `mese` ASC
    """
    )

  ## 'Normale climatologica 1999-2020 della temperatura media mensile (°C)'
  ## 'Normale climatologica 1999-2020 della temperatura minima media mensile (°C)'
  ## 'Normale climatologica 1999-2020 della temperatura massima media mensile (°C)'
  ## 'Normale climatologica 1999-2020 dell escursione termica diurna media (°C)'
  ## 'Normale climatologica 1999-2020 delle precipitazioni cumulate mensili (mm)'
  ## 'Media 1999-2020 dei giorni piovosi nel mese (precipitazione >= 1.0 mm)'
  ## 'Media 1999-2020 delle notti tropicali nel mese (t_min >= 20°C)'
  ## 'Media 1999-2020 dei giorni di gelo nel mese (t_min < 0°C)'
  ## 'Media 1999-2020 dei giorni con temperatura massima >= 30°C nel mese'
  ## 'Normale climatologica 1999-2020 della pressione media al livello del mare (hPa)'
  ##'Normale climatologica 1999-2020 della temperatura del suolo 100-255 cm (°C)'

    query_anomalie = text(
        """
        SELECT
            YEAR(m.`time`) AS anno,
            MONTH(m.`time`) AS mese,
            AVG(m.`temperature_2m (°C)`) AS temp_mensile,
            AVG(m.`temperature_2m (°C)`) - c.`norm_t_media` AS anomalia
        FROM meteo_storico m
        INNER JOIN clima_normale_mensile c
            ON MONTH(m.`time`) = c.`mese`
        WHERE m.`temperature_2m (°C)` IS NOT NULL
        GROUP BY YEAR(m.`time`), MONTH(m.`time`), c.`norm_t_media`
        ORDER BY anno ASC, mese ASC
        """
    )

    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
    if df.empty:
        return {}
    df_anomalie = pd.read_sql(query_anomalie, con=connection)

    df["mese"] = pd.to_numeric(df["mese"], errors="coerce")
    df = df.dropna(subset=["mese"]).sort_values("mese")

    tabella_mesi = df[["mese", "temp_media", "temp_max", "temp_min"]].copy()
    tabella_mesi["mese"] = tabella_mesi["mese"].astype(int)

    if not df_anomalie.empty:
        df_anomalie["anno"] = df_anomalie["anno"].astype(int)
        df_anomalie["mese"] = df_anomalie["mese"].astype(int)
        df_anomalie["temp_mensile"] = df_anomalie["temp_mensile"].round(2)
        df_anomalie["anomalia"] = df_anomalie["anomalia"].round(2)
        anomalie_records = df_anomalie.to_dict(orient="records")
    else:
        anomalie_records = []

    return {
        "medie_mensili": tabella_mesi.to_dict(orient="records"),
        "normali_complete": df.to_dict(orient="records"),
        "anomalie_mensili": anomalie_records,
        "trend_annuale": [],
        "precipitazioni_annuali": [],
    }