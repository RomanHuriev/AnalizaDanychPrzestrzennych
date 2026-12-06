# Laboratorium 3: Simple Cars Detector

Aplikacja Streamlit: wczytuje ortofotomapę GeoTIFF, wykrywa pojazdy modelem YOLO11n-obb (kafelki) i rysuje ramki na interaktywnym podglądzie Plotly.

Kod: `app.py`. Dane: `dane/`. Screenshoty: `wyniki/`.  
Demo: https://simple-cars-detector.streamlit.app/

---

## Krok 0. Środowisko

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install "streamlit>=1.50" ultralytics rasterio plotly pandas pillow
streamlit run app.py
```

Struktura: `app.py`, `dane/` (GeoTIFF), `wyniki/` (screenshoty). Model `yolo11n-obb.pt` (~6 MB) pobiera się przy pierwszym uruchomieniu.

---

## B1. Pusta strona Streamlit

```python
import streamlit as st

st.set_page_config(page_title="Simple Cars Detector", page_icon="🚗", layout="wide")
st.title("🚗 Simple Cars Detector")
st.write("Wgraj zdjęcie lotnicze lub ortofotomapę w formacie GeoTIFF i kliknij „Wykrywaj”.")
```

**Ważne:** przy każdej interakcji Streamlit odpalą cały `app.py` od nowa.  
Dlatego później: `@st.cache_data` / `@st.cache_resource` (ciężkie rzeczy) i `st.session_state` (wyniki).

---

## B2. Wczytywanie GeoTIFF + podgląd

- `st.file_uploader` → bajty → `rasterio.io.MemoryFile` → RGB + metadane (CRS, res, transform).
- `to_uint8` — rozciągnięcie 2–98 percentyl (żeby 16-bitowe też było widać).
- Podgląd w Plotly (zoom/pan); do wyświetlenia obraz ≤3000 px jako JPEG, osie zostają w pikselach oryginału.
- Sidebar: rozmiar, CRS, rozmiar piksela, narożniki mapy (`transform * (col, row)`).

![Przed wykrywaniem — metadane i podgląd](wyniki/my_area_przed_wykrywaniem.png)

#### 🤔 8000 px × 10 cm/px — jaki obszar? Ile px ma auto ~4,5 m?

- Obszar: **800 m × 800 m** (0,64 km²).
- Auto: 4,5 / 0,1 = **45 px**.

---

## B3. Model YOLO na całym obrazie

Model: **YOLO11n-obb** (DOTA, aerial). Klasy pojazdów: `small vehicle`, `large vehicle`.  
Ładowanie: `@st.cache_resource` (jeden egzemplarz na sesję).

Predykcja na całym 8000×8000 naraz → mało wyników (u mnie **48** obiektów: 44 small, 3 large, 1 bridge), bo sieć skaluje obraz do ~1024 px i samochód (45 px) staje się plamką ~5–6 px.

![Cały obraz naraz — mało detekcji](wyniki/my_area_old_po_wykrywaniu.png)

---

## B4. Kafelki + ramki + współrzędne

- Kafelki **1024×1024**, overlap **128** → dla 8000×8000: **9×9 = 81** kafelków.
- Detekcja na każdym kafelku w natywnej rozdzielczości; środek w „inner” części kafelka usuwa duplikaty z zakładki.
- Wyniki w `st.session_state` (przeżywają suwak).
- Suwak progu pewności filtruje gotową listę bez ponownego YOLO.
- Tabela: klasa, pewność, piksele + **x, y** w EPSG:2180 (`transform * środek`).

Przy progu **0,25** na `my_area_10cm.tif`: **1536** pojazdów.

![Po kafelkach — ramki na mapie](wyniki/my_area_po_wykrywaniu.png)

#### 🤔 Ile kafelków dla 8000×8000?

Krok = 1024 − 128 = 896. Liczba pozycji: **9 × 9 = 81**.

---

## Pliki w `Lab3`

| Plik / folder | Opis |
|---------------|------|
| `app.py` | Aplikacja Streamlit |
| `dane/` | GeoTIFF (np. `my_area_10cm.tif`, `centrum_10cm.tif`) |
| `wyniki/` | Screenshoty do sprawozdania |
| `yolo11n-obb.pt` | Wagi modelu (pobierane automatycznie) |
