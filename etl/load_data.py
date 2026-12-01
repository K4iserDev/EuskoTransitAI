from pathlib import Path
import pandas as pd
from db.connection import get_db
from datetime import datetime


#Path golbalak deklaratzen ditugu. Erabiltzen da karpeta honetatik raw karpetaren fitxategiak 
#irakurtzeko
BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "raw"
ROUTE_TYPES = {"0": "tranvia", "2": "tren", "7": "funicular"}
EGUNAK = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
SALBUESPENAK= {"1": "added", "2": "removed"}


#Funtzio bat esaten diogun fitxategia irakurtzeko
def read_gtfs(fitxategi_izena):
    df = DATA / fitxategi_izena
    return pd.read_csv(df,dtype=str)


#Lista batean separatzen ditugu hitzak eta zenbakia/id 62 ateratzen dugu.
def clean_id(data):
    if pd.isna(data):
        return None
    else:
        puntu_gabe = data.strip(":")
        hitzak = puntu_gabe.split(":")
        return hitzak[-1]

#Egun formatua
def to_date(testua):
    return datetime.strptime(testua, "%Y%m%d")


#Kolektzioak 

#Agentzien dataseta garbitzen dugu eta datuen izenak murrizten ditugu
def sortu_agentziak():
    df = read_gtfs("agency.txt")
    docs = []                          
    for fila in df.to_dict("records"):
        doc = {
        "_id":   clean_id(fila["agency_id"]),            
        "name":  fila["agency_name"],
        "url":fila["agency_url"],
        "phone":fila["agency_phone"],
        "email":fila["agency_email"],
        "fare_url":fila["agency_fare_url"],
    }                 
        docs.append(doc)              
    return docs    

#Ruten dataseta garbitu izenak murriztu 
def sortu_rutak():
        df = read_gtfs("routes.txt")
        docs = []             
        for fila in df.to_dict("records"):
            doc = {
            "_id":   clean_id(fila["route_id"]),   
            "short_name": fila["route_short_name"],         
            "long_name":  fila["route_long_name"],
            "type":ROUTE_TYPES[fila["route_type"]],
            "color":"#"+fila["route_color"],
            "agency_id":clean_id(fila["agency_id"]),
        }                 
            docs.append(doc)              
        return docs  


# Zerbitzuak : calendar.txt + calendar_dates.txt dokumentu bakarrean salbuespenak lotuz 
def sortu_zerbitzuak():
    salbuespenak = {}
    for fila in read_gtfs("calendar_dates.txt").to_dict("records"):
        service_id = clean_id(fila["service_id"])
        salbuespena = {
            "date": to_date(fila["date"]),
            "type": SALBUESPENAK[fila["exception_type"]],
        }
        salbuespenak.setdefault(service_id, []).append(salbuespena)   
    docs = []
    for fila in read_gtfs("calendar.txt").to_dict("records"):

        egunak = []                                 
        for eguna in EGUNAK:
            if fila[eguna] == "1":                  
                egunak.append(eguna)

        service_id = clean_id(fila["service_id"])
        doc = {
            "_id":        service_id,
            "days":       egunak,
            "start_date": to_date(fila["start_date"]),
            "end_date":   to_date(fila["end_date"]),
            "exceptions": salbuespenak.get(service_id, []),  
        }
        docs.append(doc)
    return docs


def sortu_tarifak():

    # 1) Arauak fare_id-ka gorde: {"131024": {"origin_zone": "2", "destination_zone": "41"}, ...}
    arauak = {}
    for fila in read_gtfs("fare_rules.txt").to_dict("records"):
        fare_id = clean_id(fila["fare_id"])
        arauak[fare_id] = {
            "origin_zone":      clean_id(fila["origin_id"]),
            "destination_zone": clean_id(fila["destination_id"]),
        }

    docs = []
    for fila in read_gtfs("fare_attributes.txt").to_dict("records"):
        fare_id = clean_id(fila["fare_id"])
        araua = arauak[fare_id]                     # tarifa honen araua
        doc = {
            "_id":              fare_id,
            "price":            float(fila["price"]),
            "currency":         fila["currency_type"],
            "agency_id":        clean_id(fila["agency_id"]),
            "origin_zone":      araua["origin_zone"],
            "destination_zone": araua["destination_zone"],
        }
        docs.append(doc)
    return docs
    



#Datu basea 
def load(db, izena, docs):
    bilduma = db[izena]
    bilduma.delete_many({})                  
    resultado = bilduma.insert_many(docs)    
    print(f"{izena} bilduman kargatuta: {len(resultado.inserted_ids)} dokumentu")


if __name__ == "__main__":
    db = get_db()
    print("----------------------------------------------")
    load(db, "agencies", sortu_agentziak())
    print("----------------------------------------------")
    load(db, "routes", sortu_rutak())
    print("----------------------------------------------")
    load(db, "services", sortu_zerbitzuak())
    print("----------------------------------------------")
    load(db, "fares", sortu_tarifak())
