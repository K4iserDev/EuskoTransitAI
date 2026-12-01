"""
Leemos las variables de entorno del .env importandolo desde load_dotnev y 
recogemos la URI y el Nombre
"""

import os
from dotenv import load_dotenv 
from pymongo import MongoClient

load_dotenv()


connection = os.getenv("MONGO_URI")
name = os.getenv("DB_NAME")

client = MongoClient(connection,serverSelectionTimeoutMS=5000)

def get_db():#Una funcion para tener directamente el nombre de la base de datos.
    return client[name]

if __name__ == "__main__":
    ping = client.admin.command("ping")
    print(ping)
    print(client.list_database_names())