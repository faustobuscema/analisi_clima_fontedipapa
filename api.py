import os
import urllib.parse
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from analytics import get_termici_analytics

# 1. Carica le variabili d'ambiente dal file .env se presente (utile in locale)
load_dotenv()

# 2. Inizializzazione dell'applicazione FastAPI
app = FastAPI(
    title="TiDB Meteo API Service",
    description="Servizio REST per l'estrazione dei dati meteo da TiDB (compatibile MySQL)",
    version="1.0.0",
)

# 3. Configurazione CORS per permettere la comunicazione con Streamlit / Front-End
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Configurazione database tramite variabili d'ambiente
DB_USER = os.getenv("DB_USER")
RAW_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "4000")
DB_NAME = os.getenv("DB_NAME", "meteodb")

if not DB_USER or not RAW_PASSWORD or not DB_HOST or not DB_PORT:
    raise RuntimeError(
        "Errore critico: Credenziali del database mancanti o incomplete. "
        "Controlla le variabili d'ambiente DB_USER, DB_PASSWORD, DB_HOST e DB_PORT."
    )

DB_PASSWORD = urllib.parse.quote_plus(RAW_PASSWORD)
db_url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Ricerca del certificato CA (incluso Secret File isrgrootx1.pem su Render)
ca_candidates = [
    os.getenv("DB_SSL_CA", ""),
    "/etc/secrets/isrgrootx1.pem",
    "./isrgrootx1.pem",
    "/etc/secrets/ca.pem",
    "./ca.pem",
]
ca_path = next((p for p in ca_candidates if p and os.path.exists(p)), None)
connect_args = {"ssl": {"ca": ca_path}} if ca_path else {"ssl": {}}

engine = create_engine(
    db_url,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args=connect_args,
)


# 5. Rotte / Endpoint API

@app.get("/")
def home():
    return {
        "status": "online",
        "messaggio": "API Meteo funzionante. Accedi a /docs per testarla.",
        "ssl_ca_in_uso": ca_path,
    }


@app.get("/api/dati/{nome_tabella}")
def leggi_tabella(nome_tabella: str, limite: int = Query(default=12, ge=1, le=1000)):
    ordinamento_tabelle = {
        "meteo_storico": "`time` DESC",
        "meteo_previsioni": "`time` DESC",
        "clima_riepilogo_mensile": "`anno` ASC, `mese` ASC",
        "clima_normale_mensile": "`mese` ASC",
    }

    if nome_tabella not in ordinamento_tabelle:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Tabella '{nome_tabella}' non valida o non autorizzata. "
                f"Tabelle disponibili: {list(ordinamento_tabelle.keys())}"
            ),
        )

    try:
        order_by = ordinamento_tabelle[nome_tabella]
        with engine.connect() as connection:
            query_string = f"SELECT * FROM `{nome_tabella}` ORDER BY {order_by} LIMIT :limite"
            result = connection.execute(text(query_string), {"limite": limite})
            dati = [dict(row._mapping) for row in result]
            return {
                "tabella": nome_tabella,
                "record_trovati": len(dati),
                "risultati": dati,
            }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Errore durante l'interrogazione del database: {str(e)}",
        )


@app.get("/api/analytics/trend-termici")
def api_trend_termici():
    try:
        dati_elaborati = get_termici_analytics(engine)
        if not dati_elaborati:
            raise HTTPException(status_code=404, detail="Nessun dato trovato per elaborare l'analisi.")
        return dati_elaborati
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Errore durante l'elaborazione dell'analisi climatica: {str(e)}",
        )