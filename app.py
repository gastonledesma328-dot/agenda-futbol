from flask import Flask, jsonify
import requests
from bs4 import BeautifulSoup
from collections import defaultdict

app = Flask(__name__)

BASE_URL = "https://www.espn.com.ar"
CALENDARIO_URL = BASE_URL + "/futbol/calendario"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

def obtener_agenda():
    html = requests.get(CALENDARIO_URL, headers=HEADERS, timeout=15).text
    soup = BeautifulSoup(html, "html.parser")

    ligas = defaultdict(list)
    filas = soup.find_all("tr", class_="Table__TR")

    for fila in filas:
        # ===== LIGA =====
        liga_div = fila.find_previous("div", class_="Table__Title")
        liga = liga_div.text.strip() if liga_div else "Liga desconocida"

        # ===== EQUIPOS =====
        equipos = fila.find_all("span", class_="Table__Team")
        if len(equipos) < 2:
            continue

        local = equipos[0].text.strip()
        visitante = equipos[1].text.strip()

        # ===== VALORES POR DEFECTO =====
        estado = "Próximamente"
        minuto = ""
        horario = ""
        gl, gv = "-", "-"

        # ===== FECHA / HORARIO / EN VIVO =====
        date_td = fila.find("td", class_="date__col")
        if date_td:
            # EN VIVO
            if date_td.find("a", class_="Schedule__liveLink"):
                estado = "En Vivo"
                horario = "EN VIVO"
            else:
                horario = date_td.text.strip()

        # ===== MARCADOR (LIVE O FINAL) =====
        marcador_link = fila.find("a", class_="AnchorLink at")
        if marcador_link:
            texto = marcador_link.text.replace("\xa0", "").strip()
            if "-" in texto:
                partes = texto.split("-")
                if len(partes) == 2 and partes[0].strip().isdigit():
                    gl = partes[0].strip()
                    gv = partes[1].strip()
                    estado = "Finalizado"

        # ===== DATOS EN VIVO DETALLADOS =====
        if estado == "En Vivo" and marcador_link and "href" in marcador_link.attrs:
            try:
                partido_url = BASE_URL + marcador_link["href"]
                html_p = requests.get(partido_url, headers=HEADERS, timeout=10).text
                soup_p = BeautifulSoup(html_p, "html.parser")

                # Minuto
                m = soup_p.find("span", class_="hsDdd")
                if m:
                    minuto = m.text.strip()

                # Goles
                goles = soup_p.select("div.mLASH.JoYgb")
                if len(goles) >= 2:
                    gl = goles[0].text.strip()
                    gv = goles[1].text.strip()

            except Exception:
                pass

        # ===== GUARDAR PARTIDO =====
        ligas[liga].append({
            "local": local,
            "visitante": visitante,
            "estado": estado,
            "minuto": minuto,
            "goles_local": gl,
            "goles_visitante": gv,
            "horario": horario
        })

    return ligas

@app.route("/agenda")
def agenda():
    return jsonify(obtener_agenda())

@app.route("/")
def home():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
