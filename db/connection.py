"""
Leemos las variables de entorno del .env importandolo desde load_dotnev y 
recogemos la URI y el Nombre
"""

#docker exec -it mongo-nl-assistant mongosh -u admin -p admin


import os
from dotenv import load_dotenv 
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, OperationFailure   # ← arriba, con los otros imports


load_dotenv()

connection = os.getenv("MONGO_URI")
name = os.getenv("DB_NAME")

client = MongoClient(connection,serverSelectionTimeoutMS=5000)

def get_db():#Una funcion para tener directamente el nombre de la base de datos.
    return client[name]

if __name__ == "__main__":
    try:
        ping = client.admin.command("ping")         
        print("✅ Zerbitzariarekin konektatuta:", ping)
        print("Datubasearen lista:" ,client.list_database_names())
    except ServerSelectionTimeoutError:
        print("❌ MongoDB ez du erantzuten. Kontenedorea martxan dago?")
    except OperationFailure as e:
        print(f"❌ Autentifikazio errorea. Begiratu erabiltzailea/pasahitza : {e}")