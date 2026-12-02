# Laboratorium 2: GeoPandas i Rasterio (Opole)

Notatniki: `lab_geopandas.ipynb`, `lab_rasterio.ipynb`. Dane wejściowe: folder `dane/`.

---

## Krok 0. Środowisko

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install geopandas rasterio matplotlib mapclassify folium jupyter
jupyter lab
```

Struktura: `dane/` (CSV, GeoJSON, GeoTIFF), `wyniki/` (wyniki i screenshoty).

---

## Część A: GeoPandas

### A1. Geometria i GeoDataFrame od zera

GeoPandas = **pandas** (tabele) + **Shapely** (geometrie).

```python
from shapely.geometry import Point, Polygon
import geopandas as gpd

rynek = Point(17.9226, 50.6681)  # (x, y) = (lon, lat) — w GIS odwrotnie niż w mowie potocznej
square = Polygon([(17.92, 50.66), (17.93, 50.66), (17.93, 50.67), (17.92, 50.67)])

places = gpd.GeoDataFrame(
    {"name": ["Rynek", "Square"]},
    geometry=[rynek, square],
    crs="EPSG:4326",
)
```

**Punkt kontrolny:** `places.crs` = EPSG:4326, `geom_type` = Point i Polygon.

---

### A2. Wczytanie surowych danych

CSV to zwykła tabela z kolumnami współrzędnych:

```python
import pandas as pd

raw = pd.read_csv("dane/pm25_sensors.csv", parse_dates=["measured_at"])
raw[["lat", "lon", "pm25"]].describe()
raw.isna().sum()
raw.duplicated().sum()
```

**Punkt kontrolny:** 145×5, min `pm25` = −999, min `lat` ≈ 17,87, braki w lat/lon, 5 duplikatów.

#### 🤔 Minimum lat wynosi ok. 17,9. Opole leży na szerokości ok. 50,7°. Skąd się wzięło 17,9?

Wartość ~17,9° to w rzeczywistości **długość geograficzna** - w części wierszy kolumny `lat` i `lon` są **zamienione miejscami**.

---

### A3. Czyszczenie danych

```python
df = raw.copy()
df = df.drop_duplicates()
df = df.dropna(subset=["lat", "lon"])

swapped = df["lat"].between(14, 24.5) & df["lon"].between(49, 55)
df.loc[swapped, ["lat", "lon"]] = df.loc[swapped, ["lon", "lat"]].to_numpy()  # ważne: .to_numpy()!

df = df[df["pm25"] >= 0].reset_index(drop=True)
```

**Punkt kontrolny:** 145 → 140 → 134, naprawione 3 wiersze, na końcu **130** wierszy; lat ~50,6–50,8, pm25 ~9–35.

#### 🤔 Wiersze z zamienionymi współrzędnymi naprawiliśmy, a wiersze z -999 usunęliśmy. Dlaczego potraktowaliśmy je inaczej?

- **Zamienione lat/lon** da się zamieni miejscami - to błąd zapisu, nie pomiaru.
- **−999** to kod błędu czujnika; prawdziwej wartości PM2.5 nie da się odzyskać, więc wiersz trzeba usunąć.

---

### A4. Z tabeli do GeoDataFrame

```python
sensors = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(df["lon"], df["lat"]),  # x = lon, y = lat!
    crs="EPSG:4326",
)
sensors.explore(column="pm25", cmap="Oranges", marker_kwds={"radius": 6})
```

**Punkt kontrolny:** Point, EPSG:4326, `total_bounds` ≈ `[17.79, 50.62, 18.02, 50.77]` - punkty w Opolu.

![Czujniki PM2.5 poprawnie w Opolu](wyniki/Screens/Sensory_Opole.png)

#### 🤔 Co by się stało, gdyby zamienić argumenty: points_from_xy(df["lat"], df["lon"])? Sprawdź i obejrzyj mapę. Gdzie wylądowały czujniki?

Argumenty są zamienione: x≈50,7 i y≈17,9. Punkty lądują na Półwyspie Arabskim (**Jemen / granica z Omanem**), a nie w Polsce.

![Błędna kolejność współrzędnych — czujniki w Jemenie](wyniki/Screens/Sensory_Jemen.png)

---

### A5. Układy współrzędnych

W EPSG:4326 odległość wychodzi w **stopniach** (~0,045) - bez sensu do buforów i powierzchni. W Polsce liczymy w **EPSG:2180** (PUWG 1992, metry):

```python
sensors_m = sensors.to_crs("EPSG:2180")
# odległość między pierwszymi czujnikami ≈ 4906 m
```

Porównanie Gdańsk–Zakopane: geodezyjna ≈ 569,3 km; EPSG:2180 błąd ≈ −0,07%; **EPSG:3857 (Web Mercator) błąd ≈ +62%**.

**Zasada:** przechowuj w 4326, licz w 2180, mapy webowe mogą używać 3857 — ale nie do pomiarów.

---

### A6. Poligony: dzielnice Opola

```python
districts = gpd.read_file("dane/opole_districts.geojson").to_crs("EPSG:2180")
districts["area_km2"] = districts.area / 1e6
```

**Punkt kontrolny:** 29 dzielnic, miasto **148,8 km²**; największa Czarnowąsy (~14,1), najmniejsza Borki (~0,66).

![Dzielnice Opola](wyniki/Screens/Miejscowosci_Opole.png)

#### 🤔 Gdyby policzyć .area bez to_crs, jaki wynik byśmy dostali i dlaczego GeoPandas wyświetla wtedy ostrzeżenie?

Wynik w **stopniach kwadratowych** (~0,019°²), nie w km². GeoPandas ostrzega, bo powierzchnia w układzie geograficznym nie ma sensu metrycznego.

---

### A7. Złączenie przestrzenne (`sjoin`)

```python
joined = gpd.sjoin(
    sensors_m,
    districts[["name", "geometry"]],
    how="left",
    predicate="within",
)

stats = (joined.groupby("name")
               .agg(pm25_mean=("pm25", "mean"), sensor_count=("pm25", "size"))
               .round(1))
summary = districts.merge(stats, on="name", how="left")
reliable = summary[summary["sensor_count"] >= 3]
reliable.nlargest(3, "pm25_mean")[["name", "pm25_mean", "sensor_count"]]
```

**Punkt kontrolny:** 130 czujników, 0 poza dzielnicami, 3 dzielnice bez czujnika.  
Przy ≥3 czujnikach najgorzej:

| Dzielnica    | Średnie PM2.5 | Liczba czujników |
|--------------|---------------|------------------|
| Stare Miasto | 29,6 µg/m³    | ≥3               |
| Śródmieście  | 26,8 µg/m³    | ≥3               |
| Zaodrze      | 22,5 µg/m³    | ≥3               |

![Kartogram średniego PM2.5 w dzielnicach](wyniki/Screens/Miejscowosc_mapi_Opole.png)

#### 🤔 Spróbuj predicate="intersects" zamiast "within". Czy wynik się zmienił? Dla jakich danych by się zmienił?

Dla tych danych wynik się nie zmienia(tak samo 130 punktów) - żaden czujnik nie leży dokładnie na granicy. Różnica pojawiłaby się przy punktach na linii granicznej: `within` ich nie złapie, `intersects` - tak.

---

### A8. Bufory wokół szkół

```python
schools = gpd.read_file("dane/opole_schools.geojson").to_crs("EPSG:2180")
buffers = schools.copy()
buffers["geometry"] = schools.buffer(500)  # metry, bo EPSG:2180

near_schools = gpd.sjoin(sensors_m, buffers[["name", "geometry"]], predicate="within")
```

**Punkt kontrolny (500 m):** 19 szkół, **11** z czujnikiem w zasięgu, średnie PM2.5 ≈ **22,3 µg/m³**, pokrycie miasta ≈ **9,5%**.

![Bufory 500 m wokół szkół + czujniki](wyniki/Screens/Szkoly_Opole.png)

#### 🤔 Zmień promień na 1500 m. Ile szkół ma teraz czujnik w pobliżu? Dlaczego bufor o promieniu 1500 m policzony w EPSG:4326 (buffer(1500)) byłby katastrofą?

Przy **1500 m** czujnik w pobliżu ma już **wszystkie 19 szkół** (średnie PM2.5 ≈ 21,5 µg/m³). Bufory mocno nachodzą na siebie i pokrywają 50.4% miasta:

![Bufory 1500 m — duże nachodzenie](wyniki/Screens/Szkoly_1500_Opole.png)

**Dlaczego `buffer(1500)` w EPSG:4326 to katastrofa?**  
W 4326 jednostką jest **stopień**, nie metr. `buffer(1500)` tworzy koła o promieniu 1500° (~setki tysięcy km) — praktycznie pół globu. Bufory metryczne liczy się wyłącznie po `to_crs("EPSG:2180")`.

---

### A9. Zapis wyników

```python
from pathlib import Path
out = Path("wyniki")
out.mkdir(exist_ok=True)

summary.to_file(out / "pm25.gpkg", layer="districts", driver="GPKG")
sensors_m.to_file(out / "pm25.gpkg", layer="sensors", driver="GPKG")
summary.to_crs("EPSG:4326").to_file(out / "pm25_districts.geojson", driver="GeoJSON")
```

**Punkt kontrolny:** dwie warstwy w GPKG (`districts`, `sensors`), 29 wierszy, CRS EPSG:2180. Plik można otworzyć w QGIS `wyniki/wyniki.qgz`. 

**Schemat części A:** `read_csv` → czyszczenie → `GeoDataFrame` → `to_crs` → `read_file` → `sjoin` / `buffer` → `to_file`.

---

## Część B: Rasterio (to samo co w QGIS, ale kodem)

W Lab1 NDVI i zonal statistics robiliśmy narzędziami QGIS. Tu ten sam pipeline w Pythonie (`lab_rasterio.ipynb`):

1. **Odczyt pasm** Sentinel-2: `B04` (RED) i `B08` (NIR) przez `rasterio.open()`.
2. **Reprojekcja** do wspólnej siatki **EPSG:2180**, rozdzielczość 10×10 m (`reproject` / `calculate_default_transform`) - odpowiednik „Warp / Reproject” w QGIS.
3. **NDVI** jak w kalkulatorze rastrów:
   $$\text{NDVI} = \frac{\text{B08} - \text{B04}}{\text{B08} + \text{B04}}$$
   Średnia ≈ **0,553** (zakres ok. −0,64 … 0,93).
4. **Klasyfikacja** (`np.digitize`): woda / zabudowa / rzadka roślinność / gęsta roślinność.
5. **Statystyki strefowe** po dzielnicach (`rasterio.mask.mask`) — odpowiednik *Zonal Statistics* w QGIS.
6. Zapis `wyniki/ndvi.tif`.

![Pasma B04 i B08](wyniki/Screens/rasterio_b04_b08.png)

![Mapa i histogram NDVI](wyniki/Screens/rasterio_NDVI.png)

![Klasy NDVI](wyniki/Screens/rasterio_NDVI_Classes.png)

Przy pokryciu sceną ≥50% najwyższe średnie NDVI: **Grudzice (0,717)**, **Nadodrze (0,661)**, **Malina (0,539)**; najniższe — gęsto zabudowane **Stare Miasto (~0,36)** i **Śródmieście (~0,37)**.

![NDVI + średnie w dzielnicach](wyniki/Screens/rasterio_NDVI_miejscowosc.png)

---

## Pliki w `Lab2`

| Plik / folder | Opis |
|---------------|------|
| `lab_geopandas.ipynb` | Część A — wektory, PM2.5, bufory |
| `lab_rasterio.ipynb` | Część B — Sentinel-2, NDVI, strefy |
| `dane/` | CSV, GeoJSON dzielnic/szkół, GeoTIFF B04/B08 |
| `wyniki/pm25.gpkg` | Warstwy districts + sensors |
| `wyniki/ndvi.tif` | Raster NDVI (EPSG:2180) |
| `wyniki/Screens/` | Screenshoty do sprawozdania |
