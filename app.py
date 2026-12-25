import math
from difflib import SequenceMatcher

import folium
import requests
import streamlit as st
from streamlit_folium import st_folium
from streamlit_js_eval import get_geolocation

CATS = {
    "Pharmacie": '["amenity"="pharmacy"]',
    "Station": '["amenity"="fuel"]',
    "Café": '["amenity"="cafe"]',
    "Hôpital": '["amenity"="hospital"]',
    "Mosquée": '["amenity"="place_of_worship"]["religion"="muslim"]',
}


def haversine(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


@st.cache_data(ttl=3600, show_spinner="Recherche des lieux…")
def fetch_pois(lat, lon, cat):
    query = f"[out:json][timeout:25];nwr{CATS[cat]}(around:5000,{lat},{lon});out center;"
    r = requests.post("https://overpass-api.de/api/interpreter",
                      data={"data": query}, timeout=40,
                      headers={"User-Agent": "portfolio-map-demo"})
    r.raise_for_status()
    pois = []
    for e in r.json()["elements"]:
        c = e.get("center", e)
        name = e.get("tags", {}).get("name", f"{cat} sans nom")
        pois.append({"name": name, "pos": (c["lat"], c["lon"])})
    return pois


st.set_page_config(page_title="Carte Tunisie")
st.title("Carte Tunisie")

here = (36.8065, 10.1815)
loc = get_geolocation()
if loc and "coords" in loc:
    here = (loc["coords"]["latitude"], loc["coords"]["longitude"])
else:
    st.info("Autorisez la position. En attendant : centre de Tunis.")

cat = st.radio("Catégorie", list(CATS), horizontal=True)
text = st.text_input("Chercher par nom").strip().lower()

try:
    pois = fetch_pois(round(here[0], 4), round(here[1], 4), cat)
except requests.RequestException:
    st.error("Le serveur de lieux ne répond pas. Réessayez dans une minute.")
    pois = []

if text:
    pois = [p for p in pois
            if text in p["name"].lower()
            or SequenceMatcher(None, text, p["name"].lower()).ratio() > 0.6]
pois.sort(key=lambda p: haversine(here, p["pos"]))
pois = pois[:30]

m = folium.Map(location=here, zoom_start=14)
folium.Marker(here, tooltip="Ma position",
              icon=folium.Icon(color="red")).add_to(m)
for p in pois:
    folium.Marker(p["pos"], tooltip=p["name"]).add_to(m)

if pois:
    i = st.selectbox(
        "Destination", range(len(pois)),
        format_func=lambda k: f"{pois[k]['name']} ({haversine(here, pois[k]['pos']):.2f} km)")
    dest = pois[i]["pos"]
    d = haversine(here, dest)
    folium.PolyLine([here, dest], color="#0B5563", weight=4).add_to(m)
    st.metric("Distance à vol d'oiseau", f"{d:.2f} km")
    st.link_button(
        "Ouvrir l'itinéraire dans OpenStreetMap",
        "https://www.openstreetmap.org/directions?engine=fossgis_osrm_car"
        f"&route={here[0]},{here[1]};{dest[0]},{dest[1]}")
else:
    st.warning("Aucun lieu trouvé dans un rayon de 5 km.")

st_folium(m, height=450, use_container_width=True, returned_objects=[])
