# Laboratorium 3: Simple Cars Detector

Aplikacja napisana w Streamlit, która pozwala wczytać ortofotomapę w formacie GeoTIFF, wykryć znajdujące się na niej pojazdy za pomocą modelu YOLO11n-obb i wyświetlić wyniki na interaktywnej mapie.

Obraz jest dzielony na mniejsze fragmenty (kafelki), dzięki czemu model może dokładniej wykrywać małe obiekty, takie jak samochody. Wykryte pojazdy są oznaczane ramkami, a ich współrzędne można sprawdzić w tabeli.

---

## Krok 0. Środowisko

Do uruchomienia aplikacji potrzebny jest Python oraz kilka bibliotek. Każda z nich odpowiada za inną część programu:

- `streamlit` - interfejs aplikacji w przeglądarce.
- `ultralytics` - obsługa modelu YOLO.
- `rasterio` - odczyt plików GeoTIFF i informacji geograficznych.
- `plotly` - wyświetlanie obrazu i ramek z możliwością przybliżania.
- `pandas` - przygotowanie tabeli z wynikami.
- `pillow` - przygotowanie obrazu do wyświetlenia.

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install "streamlit>=1.50" ultralytics rasterio plotly pandas pillow
streamlit run app.py
```

Struktura projektu:

- `app.py` - główny kod aplikacji.
- `dane/` - obrazy GeoTIFF używane do testowania.
- `wyniki/`- screenshoty pokazujące działanie aplikacji.
- `cut.py` - komresja plików

Model `yolo11n-obb.pt` (około 6 MB) pobiera się automatycznie przy pierwszym uruchomieniu.

---

## B1. Pusta strona Streamlit

Na początku tworzymy prostą stronę aplikacji. Ustawiamy jej nazwę, ikonę i układ, a następnie dodajemy tytuł oraz krótką instrukcję dla użytkownika.

```python
import streamlit as st

st.set_page_config(page_title="Simple Cars Detector", page_icon="🚗", layout="wide")
st.title("🚗 Simple Cars Detector")
st.write("Wgraj zdjęcie lotnicze lub ortofotomapę w formacie GeoTIFF i kliknij „Wykrywaj”.")
```

**Ważne:** Streamlit uruchamia cały plik `app.py` ponownie po każdej interakcji użytkownika, np. po przesunięciu suwaka.

Dlatego w aplikacji wykorzystujemy:

- `@st.cache_data` i `@st.cache_resource` – żeby nie wykonywać ponownie czasochłonnych operacji i nie ładować modelu za każdym razem.
- `st.session_state` - żeby zachować wyniki wykrywania podczas kolejnych interakcji.

---

## B2. Wczytywanie GeoTIFF + podgląd

Użytkownik może wgrać własny plik GeoTIFF. Jest to format obrazu, który oprócz samych pikseli przechowuje również informacje o położeniu obrazu na mapie.

Program wykonuje kilka operacji:

- `st.file_uploader` - pozwala wybrać plik z komputera.
- `rasterio.io.MemoryFile` - umożliwia odczyt pliku bez zapisywania go na dysku.
- Następnie program odczytuje obraz, wybiera kanały RGB i pobiera metadane, takie jak CRS, rozdzielczość oraz transformacja geograficzna.
- `to_uint8` - przygotowuje wartości pikseli do wyświetlenia. Wykorzystuje zakres między 2. a 98. percentylem, dzięki czemu obraz jest lepiej widoczny, również gdy oryginalne dane mają 16 bitów.

**Praca z obrazem**

Duże ortofotomapy mogą mieć np. 8000 × 8000 pikseli. Wyświetlanie takiego obrazu bezpośrednio w przeglądarce może być obciążające.

Do podglądu tworzona jest mniejsza wersja obrazu (maksymalnie 3000 px). Oryginalny obraz pozostaje bez zmian i jest później wykorzystywany przez model YOLO.

W Plotly obraz jest wyświetlany w układzie współrzędnych oryginalnego rastra. Dzięki temu ramki wykrytych obiektów pasują do obrazu, mimo że sam podgląd jest mniejszy.

W panelu bocznym wyświetlane są dodatkowe informacje:
- rozmiar obrazu,
- CRS, czyli układ współrzędnych,
- rozmiar piksela w terenie,
- współrzędne narożników obrazu.

Współrzędne narożników są obliczane za pomocą `transform * (col, row)`. Transformacja pozwala przeliczyć pozycję piksela na rzeczywiste współrzędne geograficzne.

![Przed wykrywaniem - metadane i podgląd](wyniki/my_area_przed_wykrywaniem.png)

#### Obraz ma 8000 px boku przy pikselu 10 cm. Jaki obszar w terenie obejmuje? Ile pikseli długości ma typowy samochód osobowy (ok. 4,5 m)?

Jeżeli jeden piksel odpowiada 10 cm w terenie, to:

- 8000 × 0,1 m = **800 m** - długość jednego boku obrazu.
- Cały obraz przedstawia obszar **800 × 800 m**.
- Samochód o długości 4,5 m zajmuje około **45 pikseli**.

---

## B3. Model YOLO na całym obrazie

Do wykrywania obiektów wykorzystujemy model **YOLO11n-obb**, przygotowany do wykrywania obiektów na zdjęciach lotniczych (zbiór DOTA).

Wersja OBB (Oriented Bounding Box) oznacza, że model potrafi wykrywać obiekty za pomocą obróconych ramek. Jest to przydatne na zdjęciach lotniczych, ponieważ samochody mogą być ustawione pod różnymi kątami.

Interesują nas przede wszystkim dwie klasy:
- `small vehicle` - małe pojazdy, np. samochody osobowe.
- `large vehicle` - większe pojazdy, np. ciężarówki.

Model jest ładowany przez `@st.cache_resource`, dzięki czemu nie trzeba wczytywać go ponownie po każdej interakcji.

**Pierwszy test:** uruchamiamy model na całym obrazie 8000 × 8000 pikseli.

Problem polega na tym, że YOLO zmniejsza duży obraz do rozmiaru wejściowego modelu (około 1024 px). W rezultacie samochód, który oryginalnie zajmuje około 45 pikseli, po zmniejszeniu ma tylko około 5–6 pikseli.

Tak mały obiekt jest trudny do rozpoznania, dlatego model wykrywa znacznie mniej pojazdów, niż faktycznie znajduje się na obrazie.

W moim teście otrzymałem tylko **48 obiektów** z małej pewnośćią:
- 44 `small vehicle`,
- 3 `large vehicle`,
- 1 `bridge`.

![Cały obraz naraz — mało detekcji](wyniki/my_area_old_po_wykrywaniu.png)

---

## B4. Kafelki + ramki + współrzędne

Aby poprawić wyniki, zamiast analizować cały obraz naraz, dzielimy go na mniejsze fragmenty, czyli kafelki.

Ustawienia:
- Rozmiar kafelka: **1024 × 1024 px**.
- Overlap (zakładka): **128 px**.
- Krok przesunięcia: **1024 − 128 = 896 px**.

Zakładka oznacza, że sąsiednie kafelki częściowo pokrywają się. Dzięki temu obiekt znajdujący się na granicy jednego fragmentu może zostać lepiej wykryty na kolejnym.

Dla obrazu 8000 × 8000 powstaje **9 × 9 - 81 kafelków**.

Każdy fragment jest analizowany osobno przez YOLO, w swojej oryginalnej rozdzielczości. Dzięki temu samochody nie są tak mocno zmniejszane i model ma większą szansę je rozpoznać.

**Usuwanie duplikatów**

Ponieważ kafelki częściowo się pokrywają, ten sam samochód może zostać wykryty więcej niż raz. Dlatego sprawdzamy, czy środek wykrytego obiektu znajduje się w wewnętrznej części danego kafelka. Pozwala to ograniczyć powtarzające się detekcje z obszaru zakładki.

Po zakończeniu wykrywania wyniki są zapisywane w `st.session_state`. Dzięki temu przesunięcie suwaka nie uruchamia ponownie modelu YOLO.

**Próg pewności (confidence)** określa, jak bardzo model jest pewny wykrycia obiektu. Suwak pozwala zmieniać ten próg i filtrować już zapisane wyniki:

- niższy próg - więcej wykrytych obiektów, ale również większa szansa na błędne wykrycia;
- wyższy próg - mniej wyników, ale pozostają te, do których model ma większą pewność.

Wyniki są wyświetlane na obrazie w postaci ramek. Dodatkowo tabela zawiera:
- klasę wykrytego obiektu,
- poziom pewności,
- pozycję i rozmiar ramki w pikselach,
- współrzędne `x, y` w układzie EPSG:2180.

Współrzędne geograficzne środka pojazdu są obliczane przez `transform * środek`. Dzięki temu można odczytać nie tylko pozycję samochodu na obrazie, ale również jego położenie w rzeczywistym układzie współrzędnych.

Przy progu **0,25** na obrazie `my_area_10cm.tif` udało się wykryć **1536 pojazdów**.

![Po kafelkach — ramki na mapie](wyniki/my_area_po_wykrywaniu.png)

#### Ile kafelków powstanie dla obrazu 8000 × 8000 px?

Krok przesunięcia wynosi 896 px, ponieważ kafelki mają 1024 px i zakładkę 128 px.

Dla obrazu 8000 × 8000 potrzeba:
- 9 pozycji w poziomie,
- 9 pozycji w pionie.

Łącznie: **9 × 9 = 81 kafelków**.

---

## Pliki w `Lab3`

| Plik / folder | Opis |
|---------------|------|
| `app.py` | Główny kod aplikacji Streamlit |
| `dane/` | Pliki GeoTIFF wykorzystywane do testów |
| `wyniki/` | Screenshoty pokazujące działanie aplikacji |
| `cut.py` | komresja plików |
| `yolo11n-obb.pt` | Wagi modelu YOLO, pobierane automatycznie przy pierwszym uruchomieniu |
