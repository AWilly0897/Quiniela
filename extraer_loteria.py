import json, re, unicodedata, requests
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup

CARPETA = Path(__file__).resolve().parent
TURNOS = ["PREVIA", "PRIMERA", "MATUTINA", "VESPERTINA", "TARDE", "NOCTURNA"]
BASE_URL = "https://www.loteriasmundiales.com.ar/Quinielas"
LOTERIAS = {
    "ciudad": (f"{BASE_URL}/ciudad", "Quiniela de la Ciudad"),
    "buenosaires": (f"{BASE_URL}/buenos-aires", "Quiniela Buenos Aires"),
    "cordoba": (f"{BASE_URL}/cordoba", "Quiniela de Córdoba"),
    "santafe": (f"{BASE_URL}/santa-fe", "Quiniela de Santa Fe"),
    "entrerios": (f"{BASE_URL}/entre-rios", "Tombola de Entre Ríos"),
    "mendoza": (f"{BASE_URL}/mendoza", "Quiniela de Mendoza"),
    "uruguaya": (f"{BASE_URL}/uruguaya", "Quiniela Uruguaya"),
}
MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12
}

def limpiar(txt):
    s = unicodedata.normalize("NFKD", str(txt).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()

def parsear_fecha(txt):
    m = re.search(r"(\d{1,2})\s+de\s+([a-z]+)\s+de\s+(\d{4})", limpiar(txt))
    if not m or m.group(2) not in MESES:
        return None
    try:
        return datetime(int(m.group(3)), MESES[m.group(2)], int(m.group(1))).strftime("%Y-%m-%d")
    except ValueError:
        return None

def detectar_loteria(txt):
    t = limpiar(txt)
    mapa = {
        "entrerios": ("tombola de entre rios", "quiniela de entre rios"),
        "ciudad": ("quiniela de la ciudad",),
        "buenosaires": ("quiniela buenos aires", "quiniela de buenos aires", "provincia de buenos aires"),
        "cordoba": ("quiniela de cordoba",),
        "santafe": ("quiniela de santa fe",),
        "mendoza": ("quiniela de mendoza",),
        "uruguaya": ("quiniela uruguaya",),
    }
    for clave, frases in mapa.items():
        if any(f in t for f in frases):
            return clave
    return None

def detectar_turno(txt):
    t = limpiar(txt)
    if re.search(r"\bprevia\b", t): return "PREVIA"
    if re.search(r"\bprimera\b|\b1\s*\.?\s*[aoªº°]?\s*de la manana\b", t): return "PRIMERA"
    if re.search(r"\bmatutina\b", t): return "MATUTINA"
    if re.search(r"\bvespertina\b", t): return "VESPERTINA"
    if re.search(r"\btarde\b", t): return "TARDE"
    if re.search(r"\bnocturna\b", t): return "NOCTURNA"
    return None

def leer_premios(tabla, clave_lot):
    premios = {}
    for fila in tabla.find_all("tr"):
        celdas = [c.get_text(" ", strip=True) for c in fila.find_all(["td", "th"])]
        if len(celdas) < 4:
            continue
        for pos_txt, num in [(celdas[0], celdas[1]), (celdas[2], celdas[3])]:
            pos_txt, num = pos_txt.strip(), num.strip()
            if not pos_txt.isdigit() or not re.fullmatch(r"\d{1,5}", num):
                continue
            pos = int(pos_txt)
            if not 1 <= pos <= 20:
                continue
            if clave_lot == "uruguaya":
                num = num[-3:].zfill(3)
            else:
                num = num[-4:].zfill(4)
            if pos in premios and premios[pos] != num:
                return []
            premios[pos] = num
    return [premios[i] for i in range(1, 21)] if len(premios) == 20 else []

def extraer_loteria(url, nombre):
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    res = {"loteria": nombre, "fecha": None, **{t: [] for t in TURNOS}}

    m_fecha = re.search(
    r"(?:Cabezas del d[ií]a|Resultados del d[ií]a)\s+(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)?\s*(\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+\d{4})",
    soup.get_text(" ", strip=True),
    re.I
)
    if m_fecha:
        res["fecha"] = parsear_fecha(m_fecha.group(1))
    clave = detectar_loteria(nombre)
    if not res["fecha"] or not clave:
        return res

    conflictivos = set()
    for tabla in soup.find_all("table"):
        enc = tabla.find_previous(["h3", "h4"])
        if not enc or detectar_loteria(enc.get_text(" ", strip=True)) != clave:
            continue
        partes = [enc.get_text(" ", strip=True)]
        for el in enc.next_elements:
            if el is tabla or getattr(el, "name", None) in ("h2", "h3", "h4", "table"):
                break
            if isinstance(el, str) and el.strip():
                partes.append(el.strip())
        turno = detectar_turno(" ".join(partes))
        nums = leer_premios(tabla, clave) if turno else []
        if not turno or len(nums) != 20 or turno in conflictivos:
            continue
        if res[turno] and res[turno] != nums:
            res[turno] = []
            conflictivos.add(turno)
        elif not res[turno]:
            res[turno] = nums
    return res

def guardar_json(archivo, datos):

    fecha_nueva = datos.get("fecha")

    if not fecha_nueva:
        print(f"{archivo}: fecha no encontrada. No se modifica.")
        return False

    ruta = CARPETA / f"{archivo}.json"

    # Leer los resultados existentes
    anteriores = {}

    if ruta.exists():
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                anteriores = json.load(f)
        except (OSError, json.JSONDecodeError) as error:
            print(f"{archivo}: ERROR leyendo JSON: {error}")
            return False

    # Si es la misma fecha, conservar los turnos existentes
    if anteriores.get("fecha") == fecha_nueva:

        for turno in TURNOS:

            numeros_anteriores = anteriores.get(turno, [])
            numeros_nuevos = datos.get(turno, [])

            if len(numeros_anteriores) == 20:
                datos[turno] = numeros_anteriores

            elif len(numeros_nuevos) == 20:
                datos[turno] = numeros_nuevos

            else:
                datos[turno] = []

    # No guardar si no hay resultados completos
    if not any(len(datos.get(t, [])) == 20 for t in TURNOS):
        print(f"{archivo}: sin resultados nuevos. No se modifica.")
        return False

    # Guardar primero en un archivo temporal
    temporal = ruta.with_suffix(".json.tmp")

    try:
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=4)

        temporal.replace(ruta)

    except OSError as error:
        print(f"{archivo}: ERROR guardando JSON: {error}")
        return False

    print(f"{archivo}: resultados guardados correctamente.")
    return True


def ejecutar_extraccion():
    for archivo, (url, nombre) in LOTERIAS.items():
        print(f"\nProcesando: {nombre}")
        try:
            datos = extraer_loteria(url, nombre)
            print("Fecha:", datos["fecha"])
            for t in TURNOS:
                print(f"{t}: {len(datos[t])} numeros")
            guardar_json(archivo, datos)
        except Exception as err:
            print(f"ERROR en {nombre}: {err}")

if __name__ == "__main__":
    ejecutar_extraccion()
