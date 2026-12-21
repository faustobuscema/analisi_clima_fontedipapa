import pandas as pd
from sqlalchemy import Engine, text

def get_termici_analytics(engine: Engine):
    """Mostra per il Trend Termico e Cambiamento Climatico (1999-2020)."""
    # 1. Estraiamo solo i dati strettamente necessari per ottimizzare le performance
    query = text(
        """
        SELECT 
        `mese`,
        `norm_t_media` AS temp_media, -- as 'Normale climatologica 1999-2020 della temperatura media mensile (°C)',
        `norm_t_max` AS temp_max,  -- as 'Normale climatologica 1999-2020 della temperatura minima media mensile (°C)',
        `norm_t_min` AS temp_min,  -- as  'Normale climatologica 1999-2020 della temperatura massima media mensile (°C)',
        `norm_escursione`,      -- as 'Normale climatologica 1999-2020 dell escursione termica diurna media (°C)',
        `norm_pioggia_mm`,      -- as 'Normale climatologica 1999-2020 delle precipitazioni cumulate mensili (mm)',
        `norm_giorni_piovosi`,  -- as 'Media 1999-2020 dei giorni piovosi nel mese (precipitazione >= 1.0 mm)',
        `norm_notti_tropicali`, -- as 'Media 1999-2020 delle notti tropicali nel mese (t_min >= 20°C)',
        `norm_giorni_gelo`,     -- as 'Media 1999-2020 dei giorni di gelo nel mese (t_min < 0°C)',
        `norm_giorni_caldi_30`, -- as 'Media 1999-2020 dei giorni con temperatura massima >= 30°C nel mese',
        `norm_pressione_msl`,   -- as 'Normale climatologica 1999-2020 della pressione media al livello del mare (hPa)',
        `norm_suolo_profondo`,  -- as 'Normale climatologica 1999-2020 della temperatura del suolo 100-255 cm (°C)'
        FROM clima_normale_mensile
    """
    )

    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)

    if df.empty:
        return {}

    # Tabella clima_normale_mensile
    # Calcola, la temperatura media di ciascuno dei 22 mesi di luglio nell'intervallo 1999-2020
    # e poi fa la media di questi 22 valori per Luglio ottieni norm_t_media (es. 24,8 °C).

    df["mese"] = pd.to_numeric(df["mese"], errors="coerce")
    df = df.dropna(subset=["mese"]).sort_values("mese")

    tabella_mesi = df[["mese", "temp_media", "temp_max", "temp_min"]].copy()
    tabella_mesi["mese"] = tabella_mesi["mese"].astype(int)

    return {
        "medie_mensili": tabella_mesi.to_dict(orient="records"),
        "normali_complete": df.to_dict(orient="records"),
        # Placeholder per compatibilità con le altre sezioni della dashboard
        "anomalie_mensili": [],
        "trend_annuale": [],
        "precipitazioni_annuali": [],
    }