import streamlit as st
import requests
import re
from google import genai

TMDB_API_KEY = st.secrets["TMDB_API_KEY"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]


client = genai.Client(api_key=GEMINI_API_KEY)


def buscar_pelicula_tmdb(titulo):
    titulo_limpio = re.sub(r'[\.\"\']', '', titulo).strip()
    url = "https://api.themoviedb.org/3/search/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "query": titulo_limpio,
        "language": "es-ES",
        "include_adult": "false"
    }
    
    try:
        r = requests.get(url, params=params)
        if r.status_code == 200:
            resultados = r.json().get("results", [])
            if resultados:
                peli = resultados[0]
                poster_path = peli.get("poster_path")
                poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None
                return {
                    "titulo": peli.get("title"),
                    "sinopsis": peli.get("overview") or "Sin sinopsis disponible.",
                    "rating": round(peli.get("vote_average", 0), 1),
                    "poster": poster_url
                }
    except Exception:
        pass
    return None


st.title("🎬 Recomendador de Películas con IA")
st.write("Escribe qué tipo de películas buscas y la IA te recomendará las mejores opciones.")

prompt_usuario = st.text_input("¿Qué tienes ganas de ver hoy?", placeholder="Ej: Comedias argentinas clásicas")

if st.button("Buscar Recomendaciones"):
    if prompt_usuario:
        with st.spinner("La IA está seleccionando tus películas..."):
            prompt_ia = (
                f"El usuario busca: '{prompt_usuario}'. "
                "Recomienda exactamente 3 películas populares. "
                "Devuelve ÚNICAMENTE los 3 títulos exactos en su idioma original o español separados por comas, sin números ni explicaciones. "
                "Ejemplo: Interstellar, Inception, About Time"
            )
            
            modelos_respaldo = [
                "gemini-3.6-flash",
                "gemini-3.5-flash",
                "gemini-3.5-flash-lite"
            ]
            
            response = None
            for mod in modelos_respaldo:
                try:
                    response = client.models.generate_content(
                        model=mod,
                        contents=prompt_ia,
                    )
                    if response and response.text:
                        break
                except Exception:
                    continue

            if response and response.text:
                titulos = [re.sub(r'[\.\"\']', '', t).strip() for t in response.text.split(",") if t.strip()]
                cols = st.columns(3)
                
                for idx, titulo in enumerate(titulos[:3]):
                    datos = buscar_pelicula_tmdb(titulo)
                    with cols[idx]:
                        if datos:
                            if datos["poster"]:
                                st.image(datos["poster"], use_container_width=True)
                            st.subheader(datos["titulo"])
                            st.caption(f"⭐ {datos['rating']}/10")
                            st.write(datos["sinopsis"])
                        else:
                            st.subheader(f"🍿 {titulo}")
                            st.caption("⭐ Recomendación destacada")
                            st.write("Película recomendada por la IA para tu búsqueda.")
            else:
                st.error("Servidores con alta demanda. Intenta presionar el botón de nuevo.")
    else:
        st.warning("Escribe una idea o género para buscar.")