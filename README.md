**English** · [Polski](#wersja-polska)

# Climate: the temperature record, forests, carbon, ice, sea level and net zero

A two-part data study built from raw public files. No conclusion is assumed: every claim is written down together with the result that would refute it, and several popular claims did not survive, on both sides of the argument.

| | Page | What it covers |
|---|---|---|
| **Part one** | [rmportfolio.co.uk/case-studies/climate.html](https://rmportfolio.co.uk/case-studies/climate.html) | How fast the surface warms, whether records from different teams agree, 194 countries and territories one by one, and the Sun, CO₂ and El Niño put through the same tests |
| **Part two** | [rmportfolio.co.uk/case-studies/climate-forests-carbon.html](https://rmportfolio.co.uk/case-studies/climate-forests-carbon.html) | Where emitted carbon goes, what logging and planting do to CO₂ and local temperature, whether cities are warmer than the land around them, ice, sea level, and what net zero has delivered. Eleven hypotheses, 43 charts. Details: [research/README.md](research/README.md) |

Both pages are bilingual (EN/PL). Both parts are also Kaggle notebooks ([part one](https://www.kaggle.com/code/robertmaszkiewski/climate-7-claims-vs-raw-temperature-records), [part two](https://www.kaggle.com/code/robertmaszkiewski/climate-ii-10-claims-on-forests-ice-and-net-zero)) that download every file from its publisher and run from start to finish. The notebook for part two holds the main charts; the page has all 35.

**Author:** Robert Maszkiewski · [LinkedIn](https://www.linkedin.com/in/robert-maszkiewski) · [rmportfolio.co.uk](https://rmportfolio.co.uk)

## Part one: findings

![World temperature 1850–2025 with its uncertainty](docs/figures/01_world_temperature.png)

- **The world warmed by 1.53 °C in 2024 and 1.41 °C in 2025**, against 1850–1900 (HadCRUT5). The rise is not one straight line: +0.16 °C per decade in 1910–1945, flat in 1945–1975, +0.21 since 1975.
- **Five records from five teams agree on the direction.** From 1979 to 2024 four surface records give 0.20–0.21 °C per decade. The UAH satellite record, which uses no weather stations, gives less: 0.15.
- **The start year does not matter.** All 162 start years from 1850 to 2011 give warming up to 2025, each beyond two standard errors. The slower pace of 1998–2012 (+0.12 ± 0.10 per decade, a range that still includes the usual +0.21) did not last (+0.24 ± 0.06 for 1998–2025).
- **England has warmed at least as fast before.** The 50 years 1688–1737 gained 0.38 ± 0.11 °C per decade, the last 50 years 0.32 ± 0.11. What the 367-year record never reached before is the present level: 10.4 °C over the last 30 years against 9.5 °C in the best 30 years before 1900.
- **Countries warm at very different rates**, from 0.07 to 0.58 °C per decade since 1960 (Falkland Islands, Norway with Svalbard; mainland Norway alone 0.50). The middle one is at 0.25, Poland at 0.37, the United Kingdom at 0.28. All 194 trends are positive; in one, Kiribati, the uncertainty touches zero.
- **"Winters warm most" is not a rule.** Among 80 countries north of the tropics summer warmed most in 41, winter in 21, spring in 13 and autumn in 5.
- **Rising solar activity cannot explain the warming since the 1950s.** Sunspot activity fell by 55% from its 1954 peak while temperature rose by 1.01 °C. This alone does not prove that CO₂ is the cause.
- **CO₂ passes a prediction test.** Fitted only on 1850–1990, it predicts 1991–2025 with an average miss of 0.15 °C, against 0.50 °C for a straight line. It runs 0.26 °C low in the last five years, so CO₂ alone does not cover all of the recent rise.
- **Raw correlation proves nothing.** CO₂ and temperature score 0.96, but so nearly does world production of wood panels (0.94), a control chosen because it makes no sense. In year-to-year changes CO₂ keeps 0.37 and the panels 0.02.

| Every 50-year trend in England | Warming rate and latitude | CO₂ prediction test |
|---|---|---|
| ![Every 50-year trend](docs/figures/02_every_50_year_trend.png) | ![Rate by latitude](docs/figures/03_rate_by_latitude.png) | ![CO₂ prediction test](docs/figures/04_co2_prediction_test.png) |

## Correction to the first version

The first version of part one (June 2026) had three faults, now fixed:

1. **Country rates came from thinned data**: one year in five up to 2020, then every year from 2021, so the recent warm years weighed too much. The mean rate was 0.289 °C per decade instead of 0.270, and it was too high in 145 of 181 countries (Paraguay 0.28 → 0.20, Japan 0.38 → 0.30). Norway went the other way, 0.53 → 0.58. All years are now used, for 194 countries and territories.
2. **Seasonal changes mixed two sources** (Berkeley Earth 1850–1887 and ERA5 2020–2024) and rested on only five recent years. They now compare 1996–2025 with 1951–1980 in one source.
3. **"The Sun is ruled out"** went further than the data. The claim is now limited to the years since the 1950s.

The old files (`index.html`, `index-en.html`, `process.py`, `data/`) are kept for the record and **still show the old numbers**. Use the live page.

### Correction, 25 December 2026

A full recount from the raw files, 28,764 numbers, found no error in a sum, a column or a row, and changed no verdict. It did find this:

1. **Three figures off by 0.01.** The trend of 1910–1945 is +0.16, not +0.15 (rounded twice). The average miss of the CO₂ test is 0.15 °C, not 0.14 (misses of opposite sign had cancelled). The year-to-year correlation of CO₂ is 0.37, not 0.36 (CO₂ came from a rounded file of the first version; the script now reads the raw ice-core file).
2. **"Norway" includes Svalbard, "France" its overseas departments.** The rows are now labelled. Mainland Norway alone warms by 0.50 °C per decade, just behind Iceland.
3. **The United Arab Emirates fell between two groups** because their latitude was rounded. There are 80 countries north of the tropics, not 79.
4. **Wording.** The 95% band leaves out the uncertainty of the 1850–1900 mean itself (with it the Met Office gives ±0.09 °C for 2025), and the slower pace of 1998–2012 and the faster pace of 1688–1737 are not clear of the usual range.

## Sources

| Data | Publisher | Period | Kind |
|---|---|---|---|
| [HadCRUT5](https://www.metoffice.gov.uk/hadobs/hadcrut5/) world and hemispheres | Met Office, University of East Anglia (OGL v3.0) | 1850–2025 | measured |
| [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) | NASA GISS | 1880–2025 | measured |
| [NOAAGlobalTemp](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series) | NOAA NCEI | 1850–2025 | measured |
| [Berkeley Earth](https://berkeleyearth.org/data/) | Berkeley Earth (CC BY-NC 4.0); file no longer updated by the publisher | 1850–2024 | measured |
| [UAH v6.1 lower troposphere](https://www.nsstc.uah.edu/data/msu/v6.1/tlt/) | University of Alabama in Huntsville | 1979–2025 | satellite |
| [Central England Temperature](https://www.metoffice.gov.uk/hadobs/hadcet/) | Met Office (OGL v3.0) | 1659–2025 | measured |
| [ERA5 by country, monthly](https://ourworldindata.org/grapher/average-monthly-surface-temperature) | Copernicus, via Our World in Data (CC BY 4.0) | 1940–2025 | modelled (reanalysis) |
| CO₂: [Law Dome ice](https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/law/law2006.txt), [Mauna Loa](https://gml.noaa.gov/ccgg/trends/) | NOAA | 1850–2025 | measured |
| [Sunspot number v2.0](https://www.sidc.be/SILSO/) | SILSO, Royal Observatory of Belgium, Brussels (CC BY-NC 4.0) | 1700–2025 | measured |
| [Oceanic Niño Index](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php) | NOAA CPC | 1950–2025 | measured |
| [Wood-based panels](https://www.fao.org/faostat/en/#data/FO), the nonsense control | FAOSTAT, FAO | 1961–2024 | reported by countries |
| [Natural Earth](https://www.naturalearthdata.com/) 1:110m, positions of countries | public domain | – | map |

Addresses, download dates, sizes and checksums of all files: [`research/data/raw/manifest.json`](research/data/raw/manifest.json). The raw files themselves are not in the repository. Sources for part two are listed in [research/README.md](research/README.md).

## Method in short

- **Trend** = straight-line fit to annual means. The ± range is two standard errors, widened for the tendency of warm years to follow warm years.
- **Country rates** cover 1960–2025. ERA5 has less to work with in the 1940s, so those years are drawn but not used.
- **Correlations** are computed three ways: raw, with each series' own trend removed, and as year-to-year change. CO₂ enters as its logarithm, El Niño as the winter before. A nonsense control goes through the same steps.
- **Limits:** ERA5 is a model fed with observations, not a direct measurement. The four surface records share many stations and, in pairs, the same source of ocean data, so they check each other's method more than each other's raw readings. A country mean hides mountains, coasts and cities. The page does not run physics or climate models, so it tests claims about data and does not prove a cause.

## Repository

```
├── README.md
├── docs/figures/                  charts used in this README
├── notebooks/                     one notebook per part (the Kaggle versions)
├── research/                      both parts of the current study
│   ├── README.md                  part two: hypotheses, results, open issues (EN/PL)
│   ├── scripts/
│   │   ├── fetch_raw.py           downloads every raw file, writes the manifest
│   │   ├── 01 … 07                part two calculations
│   │   ├── 08_export_site_data.py data file for the part-two page
│   │   ├── 09_temperature_record.py   part one: all numbers and the page data file
│   │   └── 10_city_heat.py        part two: cities against the land around them
│   └── data/
│       ├── raw/manifest.json      where each file came from
│       └── processed/             results (JSON, CSV)
├── index.html, index-en.html      first version of part one, superseded
├── process.py, data/              its script and data, superseded
```

## Run it

Python 3.14 with pandas, numpy, scipy, statsmodels, openpyxl, requests, pycountry. The download is about 1.5 GB, of which 1.3 GB is the city data of part two.

```
cd research
python -X utf8 scripts/fetch_raw.py
python -I -X utf8 scripts/03_wood_use.py
python -I -X utf8 scripts/09_temperature_record.py
```

Script 03 comes first because the nonsense control uses its output. The full order for part two is in [research/README.md](research/README.md).

---

# Wersja polska

[English](#climate-the-temperature-record-forests-carbon-ice-sea-level-and-net-zero) · **Polski**

## Klimat: zapis temperatury, lasy, węgiel, lód, poziom mórz i net zero

Dwuczęściowe badanie danych zbudowane z surowych plików publicznych. Żaden wniosek nie jest założony z góry: każda teza jest zapisana razem z wynikiem, który by ją obalił, i kilka popularnych tez nie przetrwało, po obu stronach sporu.

| | Strona | Co obejmuje |
|---|---|---|
| **Część pierwsza** | [rmportfolio.co.uk/case-studies/climate.html](https://rmportfolio.co.uk/case-studies/climate.html) | Jak szybko ociepla się powierzchnia, czy zapisy różnych zespołów są zgodne, 194 kraje i terytoria jeden po drugim oraz Słońce, CO₂ i El Niño sprawdzone tymi samymi testami |
| **Część druga** | [rmportfolio.co.uk/case-studies/climate-forests-carbon.html](https://rmportfolio.co.uk/case-studies/climate-forests-carbon.html) | Dokąd trafia emitowany węgiel, co wycinka i sadzenie robią z CO₂ i lokalną temperaturą, czy miasta są cieplejsze niż okolica, lód, poziom mórz i co dało net zero. Jedenaście hipotez, 43 wykresy. Szczegóły: [research/README.md](research/README.md#wersja-polska) |

Obie strony są dwujęzyczne (EN/PL). Obie części są też notebookami na Kaggle ([część pierwsza](https://www.kaggle.com/code/robertmaszkiewski/climate-7-claims-vs-raw-temperature-records), [część druga](https://www.kaggle.com/code/robertmaszkiewski/climate-ii-10-claims-on-forests-ice-and-net-zero)), które pobierają każdy plik od wydawcy i uruchamiają się od początku do końca. Notebook części drugiej zawiera najważniejsze wykresy; strona ma wszystkie 35.

**Autor:** Robert Maszkiewski · [LinkedIn](https://www.linkedin.com/in/robert-maszkiewski) · [rmportfolio.co.uk](https://rmportfolio.co.uk)

## Część pierwsza: wyniki

- **Świat był cieplejszy o 1,53 °C w 2024 i o 1,41 °C w 2025** niż w latach 1850–1900 (HadCRUT5). Wzrost nie jest jedną prostą: +0,16 °C na dekadę w latach 1910–1945, płasko w 1945–1975, +0,21 od 1975.
- **Pięć zapisów pięciu zespołów zgadza się co do kierunku.** Od 1979 do 2024 cztery zapisy z powierzchni dają 0,20–0,21 °C na dekadę. Satelitarny zapis UAH, który nie korzysta ze stacji pogodowych, daje mniej: 0,15.
- **Rok startowy nie ma znaczenia.** Wszystkie 162 lata startowe od 1850 do 2011 dają ocieplenie do 2025, każde powyżej dwóch błędów standardowych. Wolniejsze tempo z lat 1998–2012 (+0,12 ± 0,10 na dekadę, przedział nadal obejmuje zwykłe +0,21) się nie utrzymało (+0,24 ± 0,06 dla lat 1998–2025).
- **Anglia ocieplała się już co najmniej tak szybko.** 50 lat 1688–1737 dało 0,38 ± 0,11 °C na dekadę, ostatnie 50 lat 0,32 ± 0,11. Zapis z 367 lat nigdy wcześniej nie osiągnął natomiast obecnego poziomu: 10,4 °C w ostatnich 30 latach wobec 9,5 °C w najcieplejszych 30 latach przed 1900.
- **Kraje ocieplają się w bardzo różnym tempie**, od 0,07 do 0,58 °C na dekadę od 1960 (Falklandy, Norwegia ze Svalbardem; sam kontynent 0,50). Środkowy kraj ma 0,25, Polska 0,37, Wielka Brytania 0,28. Wszystkie 194 trendy są dodatnie; w jednym, Kiribati, niepewność dotyka zera.
- **„Najmocniej ocieplają się zimy” to nie reguła.** Wśród 80 krajów na północ od zwrotnika najmocniej ociepliło się lato w 41, zima w 21, wiosna w 13, a jesień w 5.
- **Rosnąca aktywność Słońca nie może wyjaśniać ocieplenia od lat 50.** Aktywność plam słonecznych spadła o 55% od szczytu w 1954, a temperatura wzrosła o 1,01 °C. Samo to nie dowodzi, że przyczyną jest CO₂.
- **CO₂ przechodzi test przewidywania.** Dopasowane tylko do lat 1850–1990, przewiduje lata 1991–2025 ze średnim błędem 0,15 °C, wobec 0,50 °C dla linii prostej. W ostatnich pięciu latach wychodzi o 0,26 °C za nisko, więc samo CO₂ nie pokrywa całego ostatniego wzrostu.
- **Surowa korelacja niczego nie dowodzi.** CO₂ i temperatura mają 0,96, ale prawie tyle samo ma światowa produkcja płyt drewnianych (0,94), czyli kontrola wybrana dlatego, że nie ma sensu. W zmianach z roku na rok CO₂ zachowuje 0,37, a płyty 0,02.

## Poprawka do pierwszej wersji

Pierwsza wersja części pierwszej (czerwiec 2026) miała trzy błędy, teraz naprawione:

1. **Tempo krajów było liczone z przerzedzonych danych**: co piąty rok do 2020, a potem każdy rok od 2021, więc ostatnie ciepłe lata ważyły za dużo. Średnie tempo wychodziło 0,289 °C na dekadę zamiast 0,270 i było za wysokie w 145 ze 181 krajów (Paragwaj 0,28 → 0,20, Japonia 0,38 → 0,30). Norwegia zmieniła się w drugą stronę, 0,53 → 0,58. Teraz użyte są wszystkie lata, dla 194 krajów i terytoriów.
2. **Zmiany pór roku mieszały dwa źródła** (Berkeley Earth 1850–1887 i ERA5 2020–2024) i opierały się na zaledwie pięciu ostatnich latach. Teraz porównują lata 1996–2025 z 1951–1980 w jednym źródle.
3. **„Słońce wykluczone”** szło dalej niż dane. Teza jest teraz ograniczona do lat od połowy XX wieku.

Stare pliki (`index.html`, `index-en.html`, `process.py`, `data/`) zostają dla porządku i **nadal pokazują stare liczby**. Aktualna jest strona internetowa.

### Poprawka z 25 grudnia 2026

Pełne przeliczenie od surowych plików, 28 764 liczby, nie znalazło błędu w żadnej sumie, kolumnie ani wierszu i nie odwróciło żadnego wyniku. Znalazło za to:

1. **Trzy liczby różne o 0,01.** Trend 1910–1945 to +0,16, a nie +0,15 (dwa zaokrąglenia po kolei). Średni błąd testu CO₂ to 0,15 °C, a nie 0,14 (błędy przeciwnych znaków się znosiły). Korelacja CO₂ z roku na rok to 0,37, a nie 0,36 (CO₂ pochodziło z zaokrąglonego pliku pierwszej wersji; skrypt czyta teraz surowy plik z rdzeni lodowych).
2. **„Norwegia” obejmuje Svalbard, a „Francja” departamenty zamorskie.** Wiersze są teraz podpisane. Sam kontynent Norwegii ociepla się o 0,50 °C na dekadę, tuż za Islandią.
3. **Zjednoczone Emiraty Arabskie wypadły między dwiema grupami**, bo ich szerokość była zaokrąglona. Na północ od zwrotnika jest 80 krajów, a nie 79.
4. **Sformułowania.** Pas 95% nie obejmuje niepewności samej średniej 1850–1900 (razem z nią Met Office podaje ±0,09 °C dla 2025), a wolniejsze tempo 1998–2012 i szybsze 1688–1737 nie wychodzą wyraźnie poza zwykły zakres.

## Źródła

| Dane | Wydawca | Okres | Rodzaj |
|---|---|---|---|
| [HadCRUT5](https://www.metoffice.gov.uk/hadobs/hadcrut5/), świat i półkule | Met Office, University of East Anglia (OGL v3.0) | 1850–2025 | pomiar |
| [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) | NASA GISS | 1880–2025 | pomiar |
| [NOAAGlobalTemp](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series) | NOAA NCEI | 1850–2025 | pomiar |
| [Berkeley Earth](https://berkeleyearth.org/data/) | Berkeley Earth (CC BY-NC 4.0); pliku wydawca już nie aktualizuje | 1850–2024 | pomiar |
| [UAH v6.1, dolna troposfera](https://www.nsstc.uah.edu/data/msu/v6.1/tlt/) | University of Alabama in Huntsville | 1979–2025 | satelita |
| [Central England Temperature](https://www.metoffice.gov.uk/hadobs/hadcet/) | Met Office (OGL v3.0) | 1659–2025 | pomiar |
| [ERA5 według krajów, miesięcznie](https://ourworldindata.org/grapher/average-monthly-surface-temperature) | Copernicus, za Our World in Data (CC BY 4.0) | 1940–2025 | model (reanaliza) |
| CO₂: [lód Law Dome](https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/law/law2006.txt), [Mauna Loa](https://gml.noaa.gov/ccgg/trends/) | NOAA | 1850–2025 | pomiar |
| [Liczba plam słonecznych v2.0](https://www.sidc.be/SILSO/) | SILSO, Royal Observatory of Belgium, Brussels (CC BY-NC 4.0) | 1700–2025 | pomiar |
| [Oceanic Niño Index](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php) | NOAA CPC | 1950–2025 | pomiar |
| [Płyty drewnopochodne](https://www.fao.org/faostat/en/#data/FO), bezsensowna kontrola | FAOSTAT, FAO | 1961–2024 | zgłoszone przez kraje |
| [Natural Earth](https://www.naturalearthdata.com/) 1:110m, położenie krajów | domena publiczna | – | mapa |

Adresy, daty pobrania, rozmiary i sumy kontrolne wszystkich plików: [`research/data/raw/manifest.json`](research/data/raw/manifest.json). Samych surowych plików nie ma w repozytorium. Źródła części drugiej są w [research/README.md](research/README.md#wersja-polska).

## Metoda w skrócie

- **Trend** = prosta dopasowana do średnich rocznych. Zakres ± to dwa błędy standardowe, poszerzone o to, że po ciepłych latach zwykle przychodzą ciepłe.
- **Tempo krajów** obejmuje lata 1960–2025. W latach 40. ERA5 miało mniej danych, więc te lata są narysowane, ale nieużyte.
- **Korelacje** są liczone na trzy sposoby: na surowo, po usunięciu własnego trendu każdej serii i jako zmiana z roku na rok. CO₂ wchodzi jako logarytm, El Niño jako poprzedzająca zima. Bezsensowna kontrola przechodzi te same kroki.
- **Ograniczenia:** ERA5 to model karmiony obserwacjami, a nie bezpośredni pomiar. Cztery zapisy z powierzchni korzystają z wielu tych samych stacji, a parami także z tego samego źródła danych o oceanie, więc sprawdzają bardziej nawzajem swoją metodę niż surowe odczyty. Średnia krajowa ukrywa góry, wybrzeża i miasta. Strona nie liczy fizyki ani modeli klimatu, więc sprawdza tezy o danych i nie dowodzi przyczyny.

## Repozytorium

```
├── README.md
├── docs/figures/                  wykresy użyte w tym README
├── notebooks/                     po jednym notebooku na część (wersje z Kaggle)
├── research/                      obie części aktualnego badania
│   ├── README.md                  część druga: hipotezy, wyniki, otwarte sprawy (EN/PL)
│   ├── scripts/
│   │   ├── fetch_raw.py           pobiera każdy surowy plik, zapisuje manifest
│   │   ├── 01 … 07                obliczenia części drugiej
│   │   ├── 08_export_site_data.py plik danych dla strony części drugiej
│   │   ├── 09_temperature_record.py   część pierwsza: wszystkie liczby i plik danych strony
│   │   └── 10_city_heat.py        część druga: miasta wobec okolicy
│   └── data/
│       ├── raw/manifest.json      skąd pochodzi każdy plik
│       └── processed/             wyniki (JSON, CSV)
├── index.html, index-en.html      pierwsza wersja części pierwszej, zastąpiona
├── process.py, data/              jej skrypt i dane, zastąpione
```

## Jak uruchomić

Python 3.14 z pakietami pandas, numpy, scipy, statsmodels, openpyxl, requests, pycountry. Do pobrania jest około 1,5 GB, z czego 1,3 GB to dane o miastach z części drugiej.

```
cd research
python -X utf8 scripts/fetch_raw.py
python -I -X utf8 scripts/03_wood_use.py
python -I -X utf8 scripts/09_temperature_record.py
```

Skrypt 03 idzie pierwszy, bo bezsensowna kontrola korzysta z jego wyniku. Pełna kolejność dla części drugiej jest w [research/README.md](research/README.md#wersja-polska).
