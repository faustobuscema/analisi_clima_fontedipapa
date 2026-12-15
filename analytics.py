import pandas as pd
from sqlalchemy import Engine, text

def get_termici_analytics(engine: Engine):
    """Esegue i calcoli per il Trend Termico e Cambiamento Climatico (2000-2026)."""
    # 1. Estraiamo solo i dati strettamente necessari per ottimizzare le performance
    query = text(
        """
        SELECT 
            `time`, 
            `temperature_2m (°C)` AS temp,
            `precipitation (mm)` AS precipitation
        FROM meteo_storico
    """
    )

    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)

    if df.empty:
        return {}

    # Conversione della colonna temporale
    df["time"] = pd.to_datetime(df["time"])
    df["anno"] = df["time"].dt.year
    df["mese"] = df["time"].dt.month
    df["giorno"] = df["time"].dt.date
    df["ora"] = df["time"].dt.hour

    # --- METRICA A: CALCOLO DELLE ANOMALIE TERMICHE MENSILI ---
    # Media storica di riferimento di ogni mese (la "base" climatica di tutto il periodo)
    base_mensile = df.groupby("mese")["temp"].mean().to_dict()

    # Media reale registrata per ogni singolo mese di ogni anno
    medie_mensili_storiche = (
        df.groupby(["anno", "mese"])["temp"].mean().reset_index()
    )

    # Calcoliamo l'anomalia (Differenza tra la temperatura reale di quel mese e la media base di quel mese)
    medie_mensili_storiche["anomalia"] = medie_mensili_storiche.apply(
        lambda r: r["temp"] - base_mensile[r["mese"]], axis=1
    )
    medie_mensili_storiche = medie_mensili_storiche.round(2)

    statistiche_mensili = (
        df.groupby("mese")["temp"]
        .agg(
            media="mean",
            massima="max",  # Temperatura massima assoluta registrata nel mese
            minima="min"    # Temperatura minima assoluta registrata nel mese
        )
        .reset_index()
    )

    # --- METRICA B: FREQUENZA DELLE NOTTI TROPICALI (Temp min notturna >= 20°C) ---
    # Identifichiamo la temperatura minima per ogni singola notte (giorno)
    minime_giornaliere = df.groupby(["anno", "giorno"])["temp"].min().reset_index()
    
    # Contiamo quante notti all'anno la minima non è scesa sotto i 20°C
    notti_tropicali = (
        minime_giornaliere[minime_giornaliere["temp"] >= 20.0]
        .groupby("anno")["giorno"]
        .count()
        .reset_index(name="notti_tropicali")
    )

    # --- METRICA C: GIORNI DI GELATA (Temp min < 0°C) ---
    # Contiamo quanti giorni all'anno la minima è scesa sotto lo zero
    giorni_gelata = (
        minime_giornaliere[minime_giornaliere["temp"] < 0.0]
        .groupby("anno")["giorno"]
        .count()
        .reset_index(name="giorni_gelata")
    )

    # --- UNIONE DEI DATI ANNUALI (B + C) ---
    # Creiamo un framework annuale dal 2000 al 2026 per accorpare i risultati
    anni_unici = pd.DataFrame({"anno": range(df["anno"].min(), df["anno"].max() + 1)})
    aggregato_annuale = anni_unici.merge(notti_tropicali, on="anno", how="left")
    aggregato_annuale = aggregato_annuale.merge(giorni_gelata, on="anno", how="left")
    
    # Sostituiamo i valori NaN (es. anni senza notti tropicali) con 0
    aggregato_annuale = aggregato_annuale.fillna(0)

    # Aggiungiamo anche la temperatura media annuale per arricchire il trend globale
    medie_annuali = df.groupby("anno")["temp"].mean().reset_index(name="temp_media_anno")
    aggregato_annuale = aggregato_annuale.merge(medie_annuali, on="anno", how="left")

    # --- METRICA D: PRECIPITAZIONI E SICCITÀ ---
    # 1. Somma e conteggio della pioggia per anno
    precipitazioni_giornaliere = df.groupby(["anno", "giorno"])["precipitation"].sum().reset_index()

    pioggia_annuale = (
        precipitazioni_giornaliere.groupby("anno")["precipitation"]
        .agg(pioggia_totale="sum", giorni_piovosi=lambda x: (x > 0.5).sum()) # Giorni con più di 0.5mm di pioggia
        .reset_index()
    )

    # Indice di Intensità delle Precipitazioni (Pioggia totale / Giorni piovosi)
    pioggia_annuale["intensita_media"] = (
        pioggia_annuale["pioggia_totale"] / pioggia_annuale["giorni_piovosi"].replace(0, 1)
    ).round(2)

    # 2. Durata dei Periodi Secchi (Dry Spells): max giorni consecutivi con precipitation == 0 all'anno
    def calcola_max_giorni_secchi(sub_df):
        # Ordina per giorno
        sub_df = sub_df.sort_values("giorno")
        is_dry = sub_df["precipitation"] == 0
        # Trucco per contare i blocchi di True consecutivi
        consecutive_dry = is_dry.groupby((~is_dry).cumsum()).sum()
        return consecutive_dry.max() if not consecutive_dry.empty else 0

    dry_spells = (
        precipitazioni_giornaliere.groupby("anno")
        .apply(calcola_max_giorni_secchi)
        .reset_index(name="max_giorni_secchi")
    )

    # Uniamo le metriche di pioggia nel dataframe annuale esistente
    pioggia_annuale = pioggia_annuale.merge(dry_spells, on="anno", how="left")

    # --- PREPARAZIONE JSON DI OUTPUT ---
    return {
        "anomalie_mensili": medie_mensili_storiche.to_dict(orient="records"),
        "trend_annuale": aggregato_annuale.to_dict(orient="records"),
        "statistiche_mensili": statistiche_mensili.to_dict(orient="records"),
        "precipitazioni_annuali": pioggia_annuale.to_dict(orient="records")
    }
