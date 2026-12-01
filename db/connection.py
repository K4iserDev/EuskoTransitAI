"""
Leemos las variables de entorno del .env importandolo desde load_dotnev y 
recogemos la URI y el Nombre
"""

import os
from dotenv import load_dotenv 

load_dotenv()


connection = os.getenv("MONGO_URI")
name = os.getenv("DB_NAME")

print(name,connection)