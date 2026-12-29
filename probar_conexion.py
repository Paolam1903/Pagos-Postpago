from sqlalchemy import text
from conexion import obtener_conexion

try:
    motor = obtener_conexion()

    with motor.connect() as conexion:
        resultado = conexion.execute(
            text("SELECT COUNT(*) FROM public.tbl_facturas")
        )

        total_ventas = resultado.scalar_one()

        print("Conexión exitosa a PostgreSQL")
        print(f"Total de ventas: {total_ventas:,}")

except Exception as error:
    print("Error al conectar con PostgreSQL:")
    print(error)