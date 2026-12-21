# Klimat świata, kraj po kraju — uczciwa analiza danych temperaturowych

Interaktywna analiza zmian temperatury powierzchni Ziemi w **181 krajach (1940–2025)** oraz globalnie **(1850–2025)**, zbudowana na publicznych, niezależnych zbiorach danych. Projekt portfolio: mapa choropletowa z suwakiem lat, tempo ocieplenia liczone osobno dla każdego kraju, ranking, zależność od szerokości geograficznej oraz w pełni jawna metodologia.

> **Założenie metodologiczne:** nie zaczynamy od wniosku. Bierzemy najlepsze dane i pozwalamy im mówić. Wynik nie jest jednorodny — i właśnie dlatego jest wiarygodny.

## Najważniejsze ustalenia (wynikają z danych, nie z założeń)

- **Globalnie:** +1,53 °C w 2024 r. względem epoki przedprzemysłowej (HadCRUT5). Tempo od 1975 r. = **+0,21 °C/dekadę**, niemal liniowe — to utrzymujący się trend przez ~50 lat, nie jednorazowy „skok o pół stopnia".
- **Zbieżność źródeł:** za 2024 r. HadCRUT5 ≈ +1,53 °C, Berkeley Earth ≈ +1,62 °C, WMO ≈ +1,55 °C. Różnice małe, kierunek identyczny.
- **Rozrzut regionalny:** wszystkie 181 krajów ma trend dodatni, ale tempo różni się ~9× (Norwegia +0,53 vs Urugwaj +0,06 °C/dekadę). Globalna średnia ukrywa te różnice.
- **Wzorzec, nie szum:** tempo ocieplenia rośnie wraz z szerokością geograficzną (wzmocnienie arktyczne). Ląd wysokich szerokości grzeje się ~1,6× szybciej niż tropiki.
- **Wielka Brytania:** ociepla się wolniej niż kontynent (+0,27 °C/dekadę), ale z dużą zmiennością roczną (R² = 0,58). „Ocieplenie" ≠ „ładniejsza pogoda" — cieplejsza atmosfera utrzymuje więcej pary wodnej (~7 %/°C), stąd intensywniejsze opady i ekstrema.
- **Cykl sezonowy (FIN/POL/ESP):** ocieplenie nie jest równomierne w ciągu roku. Finlandia i Polska grzeją się najmocniej **zimą** (Polska +4,3 °C zimą vs +2,1 °C latem; styczeń przeszedł z −3,7 °C na +0,9 °C), Hiszpania mocniej **latem** (+2,0 °C). To przesunięcie całego rytmu pór roku, nie jednolity wzrost.
- **Central England Temperature (1659–2025):** najdłuższy ciągły zapis instrumentalny świata. Średnia 1659–1900 ≈ 9,1 °C, średnia 2000–2025 ≈ 10,5 °C (**+1,4 °C** — obie linie zaznaczone na wykresie); najcieplejsze lata to 2022–2025, najzimniejszy 1740 (6,9 °C, „mała epoka lodowa"). To termometr, nie model — ten sam region, 366 lat z rzędu.
- **CO₂ vs temperatura (1850–2024):** korelacja Pearsona **r = 0,95** (r² = 0,90) między stężeniem CO₂ a globalną temperaturą; nachylenie ≈ 1,0 °C / 100 ppm. Uczciwie: sama korelacja dwóch rosnących serii nie dowodzi przyczyny — ale dopasowanie temperatury do **ln(CO₂)** (fizyka efektu cieplarnianego) tłumaczy 89% zmienności.
- **Dzień i noc (UK, 1878 vs 2025):** najwcześniejszy rok z danymi max/min (1878, bo wtedy zaczęto mierzyć ekstrema) vs 2025. Dzień (śr. max) **+2,5 °C**, noc (śr. min) **+1,4 °C**, najmocniej zimą. Uczciwie: dwa pojedyncze lata zawierają zmienność pogodową — trwały sygnał widać w 366-letnim CET.
- **Aktywność słoneczna (1700–2024):** plamy słoneczne szczytowały ~1950–60 (Modern Maximum) i od ~1980 są płaskie/spadają (cykl 24 w 2014 — najsłabszy od stulecia), a TSI ma w erze satelitarnej lekko ujemny trend. W tym czasie temperatura rośnie ostro. Słońce i temperatura **rozchodzą się po 1980** → to wyklucza Słońce jako przyczynę współczesnego ocieplenia.

## Rozszerzenie: lasy, węgiel, lód, poziom mórz, net zero

Folder [`research/`](research/) to druga część projektu, w toku. Pytanie: dokąd trafia emitowany węgiel, jak wycinka i zalesianie wpływają na CO₂ i temperaturę, co pokazują lód i poziom mórz, i co do tej pory dało net zero. Dziesięć hipotez, każda z wynikiem, który by ją obalił; dane pobierane skryptem ze źródeł pierwotnych z zapisanym pochodzeniem.

**Stan: pierwsze przejście obliczeń (grudzień 2026), wyniki robocze przed recenzją.** Werdykty, liczby i ograniczenia: [research/README.md](research/README.md).

## Źródła danych

| Zakres | Źródło | Okres | Uwagi |
|---|---|---|---|
| Per kraj | [Our World in Data — Annual temperature anomalies](https://ourworldindata.org/grapher/annual-temperature-anomalies) (ERA5 / Copernicus, ECMWF) | 1940–2025 | Odchylenie od normy 1991–2020 |
| Globalnie | [Our World in Data — Temperature anomaly](https://ourworldindata.org/grapher/temperature-anomaly) (HadCRUT5, Met Office / UEA) | 1850–2025 | Względem 1850–1900 |
| Sezonowo (miesięcznie) | Berkeley Earth — najdłuższe dane miesięczne (przez [compgeolab](https://github.com/compgeolab/temperature-data)); ERA5/Copernicus dla 2020–2024 | XVIII w.–2024 | Cykl miesięczny FIN/POL/ESP, °C bezwzględne |
| Najdłuższy zapis | [Met Office Hadley Centre — HadCET](https://www.metoffice.gov.uk/hadobs/hadcet/) (Central England Temperature) | 1659–2025 | Najdłuższy ciągły zapis instrumentalny świata; średnia od 1659, max/min (dzień/noc) od 1878 |
| CO₂ atmosferyczne | Law Dome (NOAA/NCEI, MacFarling Meure 2006) + Mauna Loa (NOAA GML) | 1850–2024 | Rdzenie lodowe do 1958 + pomiar bezpośredni od 1959 |
| Aktywność słoneczna | Liczba plam słonecznych v2.0 — [SILSO, Royal Observatory of Belgium](https://www.sidc.be/SILSO/) | 1700–2024 | Najdłuższy wskaźnik aktywności Słońca |
| Kontrola | Berkeley Earth, NASA GISTEMP, WMO *State of the Global Climate 2024* | — | Porównanie wartości globalnych |

## Metodologia

- **Tempo ocieplenia** = nachylenie regresji liniowej (OLS) rocznych odchyleń w okresie **1960–2025** (°C/dekadę). Okres 1960+ wybrany świadomie — wczesne ERA5 (1940–1949) ma większą niepewność, więc nie wchodzi do trendu (jest tylko na wykresach przebiegu).
- **Ocieplenie łączne** = średnia 2020–2025 minus średnia 1950–1965.
- **Szerokość geograficzna** liczona jako środek ciężkości (`d3.geoCentroid`) geometrii kraju, w przeglądarce.
- **Temperatura bezwzględna** (na mapie: tooltip, panel kraju, odczyt „świat") = bazowa średnia roczna kraju 1991–2020 (ERA5) + anomalia danego roku. Odczyt globalny zakotwiczony do ERA5/Copernicus: 2024 = 15,1 °C.
- Lata per kraj próbkowane co 5 (1940–2020) + rocznie 2021–2025, dla czytelności trendu i zwartości pliku.

### Uczciwe ograniczenia
- Reanaliza (ERA5) to nie pomiar bezpośredni, lecz model asymilujący obserwacje — najlepszy dostępny zbiór o pełnym pokryciu, ale z własną niepewnością, większą przed 1950 r.
- Baza 1991–2020 oznacza, że „0" na mapie to współczesna norma kraju, a nie epoka przedprzemysłowa.
- Próbkowanie 5-letnie wygładza pojedyncze lata (zamierzone).

## Pliki

```
klimat-analiza/
├── index.html        # gotowa strona PL (otwórz w przeglądarce)
├── index-en.html     # wersja angielska / English version (pełne tłumaczenie)
├── process.py        # skrypt analityczny (pandas): liczy trendy i generuje site_data.json
├── README.md
└── data/
    ├── country_year_anomalies.csv   # surowe: kraj, rok, anomalia (181 × 22)
    ├── global_anomaly_1850_2025.csv # surowe: świat/półkule, 1850–2025
    ├── site_data.json               # przetworzone dane (mapa/rankingi) wbudowane w stronę
    ├── seasonal_data.json           # cykle miesięczne FIN/POL/ESP, 3 epoki (1850–1887 / 1951–1980 / 2020–2024)
    ├── country_baseline.json        # bazowe śr. roczne temp. bezwzględne per kraj (ERA5, ~1991–2020)
    ├── cet_1659.json                # Central England Temperature, roczne 1659–2025 (Met Office HadCET)
    ├── co2_annual.json              # CO₂ ppm roczne 1850–2024 (Law Dome + Mauna Loa)
    ├── co2viz.json                  # CO₂ + temperatura złączone + statystyki korelacji
    └── sunspots_annual.json         # liczba plam słonecznych roczna 1700–2024 (SILSO v2.0)
```

## Jak uruchomić

Otwórz `index.html` w przeglądarce — wystarczy dwuklik. Strona jest **w pełni samowystarczalna i działa offline**: biblioteki D3/topojson, geometria świata oraz wszystkie dane są wbudowane w plik (nie wymaga połączenia z internetem ani serwera lokalnego).

Aby przeliczyć metryki od zera: `python process.py` (wymaga `pandas`, `numpy`, `pycountry`). Skrypt zapisuje `site_data.json` w katalogu głównym i odtwarza 1:1 trendy, rankingi i serię globalną z `data/site_data.json` (sprawdzone: 181/181 krajów). Pola temperatury bezwzględnej w opublikowanym pliku (`base`, `worldAbs`) zostały dołączone osobnym krokiem z `country_baseline.json` — ten skrypt ich nie generuje.

---
*Dane: Our World in Data, Copernicus/ECMWF (ERA5), Met Office Hadley Centre (HadCRUT5), Berkeley Earth, WMO. Wizualizacja: D3.js, world-atlas (Natural Earth).*
