import os
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

def obtener_conexion():
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ.get("PGUSER", "postgres"),
        password=os.environ["PGPASSWORD"],
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        database="planes_postpago",
    )
    return create_engine(url, pool_pre_ping=True)