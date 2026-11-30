# Laboratorium 1: Obliczanie wskaźnika wegetacyjnego NDVI (Copernicus Sentinel-2 oraz ortofotomapa CIR)

## Cel ćwiczenia
Celem laboratorium było zapoznanie się z metodami teledetekcyjnymi oceny stanu roślinności na podstawie danych wielospektralnych w środowisku **QGIS** z wykorzystaniem znormalizowanego różnicowego wskaźnika wegetacji (**NDVI**):

$$\text{NDVI} = \frac{\text{NIR} - \text{RED}}{\text{NIR} + \text{RED}}$$

---

## Część 1. Dane satelitarne Sentinel-2 (Program Copernicus)
* **Obszar badań:** Opole i okolice
* **Źródło danych:** Copernicus Browser (kanały `B04` – pasmo czerwone RED oraz `B08` – bliska podczerwień NIR, format GeoTIFF 32-bit float)
* **Przebieg prac:** Pobrane warstwy załadowano do projektu QGIS, obliczono wskaźnik NDVI w narzędziu *Kalkulator rastrów* oraz zastosowano wizualizację pseudokolorową (`Singleband pseudocolor`, paleta `RdYlGn`).

![Mapa NDVI dla Opola na podstawie danych Sentinel-2](Export/Lab1_Czesc1.png)

---

## Część 2. Wysokorozdzielcza ortofotomapa CIR (Geoportal) i statystyka strefowa
* **Obszar badań:** Opole (arkusz `M-33-48-D-d-4-3`, dane CIR z 13.06.2025 r., rozdzielczość terenowa 0,25 m)
* **Przebieg prac:** 
  1. Na podstawie kanału 1 (`NIR`) oraz kanału 2 (`RED`) obliczono wysokorozdzielczy raster `ndvi_cir.tif`.
  2. Utworzono warstwę wektorową z poligonami testowymi obejmującymi zróżnicowane formy pokrycia terenu (pole uprawne poza miastem, zabudowa, obiekty sportowe/tereny trawiaste).
  3. Za pomocą narzędzia **Zonal Statistics** (Statystyka strefowa) wyznaczono wartości minimalne, maksymalne oraz średnie wskaźnika NDVI dla każdego poligonu.

![Mapa NDVI CIR wraz z poligonami i tabelą atrybutów](Export/Lab1_Czesc2_2.png)

### Wyniki analizy statystycznej (Zonal Statistics)

| ID poligonu | Typ pokrycia terenu | Średnie NDVI (`_mean`) | Minimum (`_min`) | Maksimum (`_max`) |
| :---: | :--- | :---: | :---: | :---: |
| **1** | Pole uprawne / teren zielony poza miastem | `0,568` | `0,146` | `0,652` |
| **2** | Obiekt sportowy / teren mieszany | `0,107` | `-0,783` | `0,502` |
| **3** | Zabudowa (dach budynku) | `-0,316` | `-0,974` | `0,299` |
| **4** | Plac / teren rekreacyjny | `0,082` | `-0,729` | `0,593` |
| **5** | Zabudowa (dach budynku) | `-0,445` | `-0,907` | `0,300` |

---

## Wnioski
1. **Pole uprawne poza miastem (poligon 1)** charakteryzuje się wysoką średnią wartością NDVI (`0,568`) oraz dodatnim minimum (`0,146`), co wskazuje na zwartą, zdrową roślinność bez udziału powierzchni sztucznych.
2. **Powierzchnie sztuczne (dachy budynków, poligony 3 i 5)** charakteryzują się ujemnymi średnimi wartościami wskaźnika NDVI (`-0,316` oraz `-0,445`), co wynika z braku chlorofilu oraz silniejszego odbicia promieniowania w paśmie czerwonym niż w bliskiej podczerwieni.
3. **Tereny mieszane (poligony 2 i 4)** wykazują niskie dodatnie wartości średnie (`~0,08–0,11`) ze względu na współwystępowanie nawierzchni utwardzonych i murawy, jednak wartości maksymalne (`0,50–0,59`) wyraźnie wskazują na obecność zdrowej roślinności trawiastej.
4. Dane wysokorozdzielcze **CIR** pozwalają na precyzyjną analizę pojedynczych obiektów miejskich, podczas gdy dane satelitarne **Sentinel-2** świetnie sprawdzają się w analizach przeglądowych w skali całego miasta i regionu.
