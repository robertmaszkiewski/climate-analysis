# Klimat: lasy, węgiel, lód, poziom mórz, net zero

**Stan: pierwsze przejście obliczeń, 21 grudnia 2026. Wyniki robocze, przed recenzją.**
Każda liczba poniżej pochodzi z plików `data/processed/findings_*.json`, które generują skrypty z folderu `scripts/`.

**Strona z wykresami:** [rmportfolio.co.uk/case-studies/climate-forests-carbon.html](https://rmportfolio.co.uk/case-studies/climate-forests-carbon.html). 35 wykresów, w tym zestawienie wszystkich serii na wspólnej osi lat z zapisem temperatury; w każdej sekcji źródła danych, uzasadnienie metody i wynik, który obaliłby tezę. Serie i liczby na stronie generuje `scripts/08_export_site_data.py` (patrz „Jak odtworzyć").

## Pytanie badawcze

> Skoro Ziemia ma lasy i oceany, które pochłaniają CO₂, to dokąd trafia węgiel, który emitujemy, i co o tym mówią pomiary? Jak wycinka i zalesianie wpływają na CO₂ i na temperaturę, lokalnie i globalnie? Czy widać to w lodzie i poziomie mórz? Kto dąży do net zero i co to do tej pory dało?

## Zasady

1. **Niczego nie zakładam w żadną stronę.** Każda teza jest zapisana jako hipoteza z wynikiem, który by ją obalił (tabela niżej). Uczciwie: w tym pierwszym przejściu kryteria zostały spisane razem z wynikami, nie przed nimi. Od tej wersji są zamrożone i kolejne przebiegi będą z nimi porównywane.
2. **Każda liczba jest policzona z pobranego pliku.** `data/raw/manifest.json` zawiera adres, datę pobrania, rozmiar i sumę SHA-256 każdego pliku. Surowe pliki nie są w repozytorium; pobiera je `scripts/fetch_raw.py`. Liczby z publikacji służą tylko jako „tezy do sprawdzenia".
3. **Każde źródło ma oznaczony rodzaj**, bo od tego zależy, ile wynik jest wart:

| Rodzaj | Co to znaczy | Przykłady w tym projekcie |
|---|---|---|
| pomiar | bezpośredni odczyt przyrządu | CO₂ i O₂ w powietrzu, mareografy (wodowskazy morskie) |
| satelita | algorytm zamienia sygnał z orbity na wielkość | lód morski, wysokość morza, utrata koron drzew |
| satelita, opracowanie autorów | gotowy produkt naukowy zbudowany na danych satelitarnych | lokalna różnica temperatury las / pole |
| raport | statystyka podana przez państwa lub organizacje | powierzchnia lasów (FAO), drewno, emisje, cele net zero |
| model | wynik modelu, nie obserwacja | emisje ze zmian użytkowania ziemi, poprawka na ruch skorupy w masie lądolodów |

4. **Korelacja w czasie jest liczona na trzy sposoby**: na surowych poziomach, po usunięciu trendu liniowego i na zmianach rok do roku. Do tego celowo bezsensowna zmienna kontrolna (światowa produkcja płyt drewnopochodnych). Dwie serie, które po prostu rosną, zawsze „korelują".
5. **Trend „od roku X" jest pokazywany dla wielu lat startowych**, żeby nie dało się wybrać wygodnego okna.

## Werdykty pierwszego przejścia

| # | Hipoteza | Co by ją obaliło | Wynik | Werdykt |
|---|---|---|---|---|
| 1 | Przyroda pochłania cały emitowany CO₂ | CO₂ w powietrzu rośnie mimo pochłaniania | CO₂ rósł w 67 z 67 lat (1959–2025). W latach 2015–2024 w powietrzu zostawało 49% emisji | **obalona** |
| 2 | Przyrost CO₂ pochodzi ze spalania | tlen nie spada albo spada dużo słabiej, niż wynika ze spalania | tlen spada na 5 stacjach; spadek to 80–86% tego, co wynika z samego spalania | **nieobalona** |
| 3 | Świat traci lasy | powierzchnia stała lub rosnąca w obu źródłach | powierzchnia −4,7% od 1990 (raport), tempo strat zwolniło; zaburzenia koron rosną (satelita); zapas węgla w biomasie bez zmian (raport) | **zależy od miary** |
| 4 | Drewno w budynkach zatrzymuje węgiel na znaczącą skalę | ilość porównywalna z emisjami z paliw kopalnych | najwyżej 0,17–0,25 GtC/rok wobec 10,0 GtC/rok. Połowa ściętego drewna jest palona | **zasada tak, skala nie** |
| 5 | Wycinka ociepla teren lokalnie | brak różnicy lub chłodniej po wycince we wszystkich pasach | tropiki +0,9 do +1,2 K, pas 20–50°N +0,5 do +0,8 K; na północ od 50°N od −0,05 do +0,18 K | **zgodna z jednym opracowaniem satelitarnym poza daleką północą, która jest nierozstrzygnięta** |
| 6 | Wycinka steruje lodem i poziomem mórz | brak korelacji po usunięciu trendu | korelacje znikają po usunięciu trendu; zmienna kontrolna wypada lepiej niż wycinka | **brak dowodu w tych danych** |
| 7 | Lód morski znika na obu biegunach | brak spadku na którymś biegunie | Arktyka: spadek w długim okresie, bez nowego rekordu od 2012. Antarktyka: wzrost do 2014, potem gwałtowny spadek | **Arktyka tak, Antarktyka niejednoznacznie** |
| 8 | Poziom mórz rośnie i przyspiesza | mareografy i satelity rozbieżne; brak wzrostu tempa | dwa niezależne przyrządy zgodne co do wzrostu i przyspieszenia | **nieobalona** |
| 9 | Lądolody tracą masę coraz szybciej | masa stała; tempo stałe lub malejące | tracą (Antarktyda −133, Grenlandia −218 Gt/rok). Tempo nie rośnie w sposób ciągły: wynik zależy od wyboru lat | **utrata tak, przyspieszenie nie wykazane** |
| 10 | Cele net zero obniżyły emisje świata | emisje świata rosną po 2015 | świat +9,9% od 2015. Kraje z celem w prawie: −10,3%, ale ich emisje spadały na długo przed tymi ustawami | **emisje świata rosną; wpływ celów nie został zbadany** |

**Czego ten projekt nie sprawdził:** że to CO₂ powoduje ocieplenie. Z korelacji szeregów czasowych nie da się tego ani wykazać, ani obalić (patrz zmienna kontrolna w części 7). Wymagałoby to pomiarów widmowych promieniowania. To propozycja osobnego modułu, jeszcze niezaplanowanego.

## Wyniki

### 1. Dokąd trafia węgiel

Źródła: NOAA GML (pomiar CO₂), Scripps O₂ Program (pomiar O₂), emisje wg Our World in Data / Global Carbon Budget 2026 (raport; emisje ze zmian użytkowania ziemi to model). Skrypt `01_carbon_budget.py`.

- CO₂: 336,86 ppm (1979) → 425,63 ppm (2025). Ani jednego roku spadku od 1959.
- Przed 1959 nie ma pomiarów w powietrzu, więc dla 1850 źródłem jest powietrze uwięzione w lodzie (rdzenie Law Dome, Antarktyda; pomiar): średnio 287 ppm w 6 próbkach datowanych na lata 1845–1855. Wobec średniej z Mauna Loa z lat 2021–2025 to +135 ppm. Według opisu w pliku źródłowym powietrze w jednej próbce z rdzeni DE08 pochodzi z okresu 10–12 lat, a niepewność datowania jest mniejsza niż ±3 lata (DE08) i ±5 lat (DSS), więc to wartość dla okolic 1850, nie dla konkretnego roku.
- Średnia 2015–2024, w gigatonach węgla na rok (GtC): paliwa kopalne 10,02, zmiany użytkowania ziemi 1,39 (model), razem 11,41. Przyrost w atmosferze 5,57 (pomiar).
- „Pochłonięte przez lądy i oceany" 5,85 GtC/rok to **różnica** między emisjami a przyrostem w powietrzu, nie osobny pomiar. Błąd w szacunku emisji przenosi się na tę liczbę.
- Ta różnica **rośnie**: 3,16 GtC/rok w latach 60. → 5,85 w latach 2015–2024. Przyroda nie „przestała działać". Emisje rosną szybciej.
- Udział emisji zostający w powietrzu: 0,35–0,49 w kolejnych dekadach, bez wyraźnego trendu. Pojedyncze lata skaczą: 2024 dało 0,68, 2025 dało 0,36.
- Tlen: podział pochłaniania na lądy i oceany (metoda Keelinga) daje w latach 2015–2025 lądy netto 1,77 GtC/rok, oceany 2,78. **Słaby punkt:** brak cytowanej wartości dla wymiany tlenu z oceanem, więc zakres dla lądów to 0,05–2,5 GtC/rok.
- Sezonowy „oddech" roślin (różnica między szczytem a dołkiem CO₂ w roku) na Alasce, 71°N: 14,5 ppm (1976–1985) → 18,5 ppm (2015–2024).

Skala: cała żywa biomasa lasów świata to około 311 GtC (raport FAO). Tyle paliwa kopalne emitują w 31 lat przy obecnym tempie.

### 2. Lasy

Dwa źródła, które mierzą **różne rzeczy** i nie wolno ich łączyć.

**FAO FRA 2025** (raport państw, 236 krajów, w tym 42 opracowania zastępcze). Skrypt `02_forests_fao.py`.

- Powierzchnia lasów: 4 344,5 mln ha (1990) → 4 140,6 mln ha (2025), czyli −4,7%. Lasy zajmują 31,8% lądów.
- Tempo zmiany netto: −10,73 mln ha/rok (lata 90.) → −4,07 mln ha/rok (2015–2025).
- Las naturalny −325 mln ha, plantacje i nasadzenia +120 mln ha (225 krajów z pełnymi danymi).

| Region | Zmiana 1990–2025 | Netto 2015–2025, mln ha/rok |
|---|---|---|
| Ameryka Południowa | −17,5% | −4,09 |
| Afryka | −15,0% | −2,96 |
| Oceania | −0,3% | +0,14 |
| Ameryka Północna i Środkowa | +0,5% | −0,25 |
| Europa (z Rosją) | +4,1% | +1,44 |
| Azja | +8,3% | +1,65 |

Najwięcej tracą netto (2015–2025, tys. ha/rok): Brazylia −2 942, Angola −510, Tanzania −469, Mjanma −290, DR Konga −283.
Najwięcej zyskują: Chiny +1 686, Rosja +942, Indie +191, Turcja +118, Australia +105.

Deklarowane wylesianie: 15,8 mln ha/rok (lata 90.) → 8,5 mln ha/rok (2020–2025). Te sumy obejmują tylko kraje, które podały dane (77–81% lasów świata), więc są zaniżone.

**Global Forest Watch / UMD** (satelita Landsat, próg 30% zwarcia koron). Skrypt `02b_forests_satellite.py`.

- Pokrywa drzew w 2000 r.: 3 993 mln ha. Utrata koron 2001–2025: 543 mln ha (13,6%).
- Tempo: 17,25 mln ha/rok (2001–2010) → 26,53 mln ha/rok (2016–2025).
- **To nie jest wylesianie.** Liczy się każde zniknięcie koron: pożar, zrąb w lesie gospodarczym, który odrośnie. Plik nie ma rocznej serii przyrostu.
- Przyczyny 2001–2025: trwałe rolnictwo 31,8%, pożary 30,1%, pozyskanie drewna 24,9%, rolnictwo żarowe 9,8%. W samym 2025: pożary 43,3%.
- Najwięcej: Rosja 92 mln ha (74% to pożary), Brazylia 76 (73% rolnictwo), Kanada 69 (68% pożary), USA 51, Indonezja 33.

### 3. Co się dzieje ze ściętym drewnem

Źródło: FAOSTAT Forestry (raport; 83,6% wolumenu drewna opałowego to szacunki FAO, nie dane państw). Skrypt `03_wood_use.py`.

- 2024: pozyskano 3 905 mln m³ drewna. **49,9% spalono jako opał.**
- Udział opału: Afryka 90,4%, Azja 58,7%, Ameryki 31,6%, Europa 22,6%, Oceania 13,5%.
- Do trwałych produktów (tarcica 445 mln m³, płyty 393 mln m³) trafia rocznie 0,17–0,25 GtC. To wartość brutto, przy założeniu 0,2–0,3 tony węgla na m³, bez odejmowania produktów, które w tym samym roku zgniły lub spłonęły.
- Wniosek: węgiel w drewnie budowlanym rzeczywiście zostaje uwięziony, ale to najwyżej 2,5% rocznych emisji z paliw kopalnych.

### 4. Lokalny wpływ wycinki na temperaturę

Źródło: Duveiller, Hooker i Cescatti 2018 (opracowanie autorów na danych satelity MODIS Aqua, 2008–2012, licencja CC0). Autorzy porównali sąsiednie piksele w tym samym klimacie tła: las obok pola lub łąki. Skrypt `07_local_temperature.py`.

**To nie jest test na surowych danych.** Skrypt podsumowuje jedno opublikowane opracowanie i porównuje je z drugim. Test na surowych pikselach jest na liście otwartych spraw.

Zmiana temperatury powierzchni po zamianie lasu na pole lub łąkę, w kelwinach (1 K = 1°C różnicy). Zakres to cztery sposoby uśredniania (wymóg 12 lub 6 miesięcy danych, waga powierzchnią lub liczbą par pikseli, średnie miesięczne).

| Pas szerokości | W dzień (ok. 13:30) | W nocy (ok. 01:30) | Średnia dobowa |
|---|---|---|---|
| na północ od 50°N | +0,7 do +0,8 | −0,6 do −0,2 | **−0,05 do +0,18** |
| 20°N–50°N | +2,1 do +2,7 | −0,8 do −0,5 | **+0,5 do +0,8** |
| 20°S–20°N (tropiki) | +2,4 do +2,7 | 0,0 do +0,2 | **+0,9 do +1,2** |
| 20°S–50°S | +2,9 do +3,2 | za mało danych | za mało danych |

- W tropikach i średnich szerokościach wycięty teren jest w dzień cieplejszy w 97–99% komórek siatki, niezależnie od sposobu liczenia.
- Na północ od 50°N wynik zależy od pory roku: grudzień–luty −0,4 K w dzień i −0,6 K w nocy, czerwiec–sierpień +1,8 K w dzień. Znak średniej rocznej zależy od tego, które komórki się uwzględni, więc **nie jest ustalony**.
- Interpretacja, nie pomiar: zimowe ochłodzenie w dzień pasuje do odsłoniętego śniegu, który odbija światło. Nie tłumaczy to jednak chłodniejszych nocy.
- **Dwa opracowania tego samego czujnika nie zgadzają się na dalekiej północy.** Li i in. 2015 podają, że wycinka na północ od 50°N chłodzi o 0,79 K, a znak odwraca się koło 45°N. Tutaj średnia roczna jest bliska zera i nie widać odwrócenia. W tropikach znak jest zgodny, a wartość o połowę mniejsza (+1,0 wobec +2,4 K).
- Ograniczenia: temperatura **powierzchni**, nie powietrza na 2 m (różnice powierzchni są większe). Tylko bezchmurne niebo. Efekt dotyczy samego wyciętego płata, bez wpływu na okolicę.

Porównanie krajów (zmiana lesistości a tempo ocieplenia wg reanalizy ERA5, skrypt `05_correlations.py`): po uwzględnieniu szerokości geograficznej korelacja cząstkowa −0,05 (p = 0,51, 158 krajów). **To nie obala efektu lokalnego.** Model ERA5 ma stałą mapę roślinności i siatkę około 31 km. Temperaturę przy gruncie koryguje stacjami pogodowymi, których w lasach tropikalnych jest mało, więc sygnał wycinki w skali kilku kilometrów jest w dużej mierze wygładzony.

### 5. Lód morski

Źródło: NSIDC Sea Ice Index v4 (satelita, od 1979; w 2025 zmiana czujnika na AMSR2). Skrypt `04_ice_sealevel.py`.

| | Trend 1979–2026 | Uwagi |
|---|---|---|
| Arktyka, wrzesień (minimum) | −0,74 ± 0,06 mln km² na dekadę (−11,6%) | rekord z 2012 nadal niepobity |
| Arktyka, marzec (maksimum) | −2,5% na dekadę | rekordowo nisko w 2025 |
| Antarktyka, luty (minimum) | −0,07 ± 0,05, nieistotny | 1979–2014 **rosła** o 4,3% na dekadę. Rekordowo nisko 2022–2025 |
| Antarktyka, wrzesień (maksimum) | −0,07 ± 0,06, nieistotny | rekord wysoki 2014, rekord niski 2023 |

Czy Arktyka „przestała topnieć"? Zależy od roku startowego, dlatego pokazuję wszystkie (wrześniowe minimum, trend do 2026, mln km² na dekadę):

| Start | 2000 | 2003 | 2005 | 2007 | 2010 | 2012 |
|---|---|---|---|---|---|---|
| Trend | −0,63 | −0,45 | −0,26 | −0,03 | −0,01 | +0,04 |
| Błąd | ±0,14 | ±0,16 | ±0,16 | ±0,17 | ±0,21 | ±0,27 |

Od 2000–2004 trend jest wyraźnie ujemny. Od 2005 w górę nie da się go odróżnić od zera, ale przy takim błędzie nie da się też odróżnić „zatrzymania" od wolniejszego spadku. Dla lutowego minimum Antarktyki trend do 2026 jest ujemny dla każdego roku startowego 1979–2014 i tym silniejszy, im późniejszy start. Skrypt liczy trendy dla wszystkich lat startowych 1979–2014; strona pokazuje je na wykresie razem z pasmem ±2 błędy standardowe.

### 6. Poziom mórz i lądolody

Źródła: PSMSL (pomiar, 1 626 mareografów), NOAA altymetria (satelita, od 1993), GFZ GravIS / GRACE (satelita plus model ruchu skorupy ICE-6G_D).

- Mareografy z co najmniej 60 latami danych od 1950 (218 stacji): mediana +1,94 mm/rok, 76,6% rośnie. Mareograf mierzy morze względem lądu: Sztokholm „opada" o 3,65 mm/rok, bo ląd się tam podnosi.
- Te same 53 stacje: 1,25 mm/rok (1900–1959) → 1,97 mm/rok (od 1960). Przyspieszyło 86,8% z nich.
- Od 1993 (536 stacji): mediana +3,42 mm/rok.
- Satelity: +3,23 mm/rok w latach 1993–2025, łącznie +104 mm. Pierwsza połowa okresu 2,64, druga 3,98 mm/rok.
- **Próba, która się nie udała:** jedna krzywa „poziom mórz świata" z samych mareografów, policzona najprostszym przepisem (mediana zmian rok do roku). Dla lat 1993–2024, gdzie można ją porównać z satelitami (3,23 mm/rok), dała 0,60 mm/rok (68 stacji ze 100 latami danych), 1,14 (95 stacji), 1,22 (135 stacji) i 3,11 (218 stacji z 60 latami od 1950). Wynik zależy od doboru stacji, bo 82–90% stacji o długim zapisie stoi na północ od 30°N, a tylko 3–6% na półkuli południowej. Dlatego strona nie pokazuje globalnej krzywej sprzed 1993, tylko surowe zapisy sześciu portów (Brest od 1807) i rozkład trendów wszystkich stacji. Rekonstrukcje innych autorów istnieją, ale są opracowaniami, nie pomiarem.

Lądolody 2002–2026 (ubytek masy, Gt/rok):

| | Cały okres | 2002–2009 | 2010–2017 | 2018–2026 |
|---|---|---|---|---|
| Antarktyda | −133 | −74 | −186 | −44 |
| Grenlandia | −218 | −203 | −240 | −168 |

- Razem około 0,97 mm poziomu mórz rocznie.
- Tempo nie rośnie w sposób ciągły. Kto porówna pierwszy okres z drugim, zobaczy przyspieszenie; kto drugi z trzecim, zobaczy hamowanie. Krzywizna dopasowania dla całego okresu wskazuje na hamowanie (Antarktyda +2,3, Grenlandia +5,2 Gt/rok²), ale 24 lata to krótko, a błędy tych liczb są zaniżone.
- Między misjami satelitarnymi jest 11 miesięcy przerwy (połowa 2017 – połowa 2018). Średnia z 12 miesięcy przed przerwą i 12 po niej: Antarktyda −951 → −1 317 Gt w 2,2 roku, czyli −168 Gt/rok, zgodnie z tempem lat 2010–2017. Nie widać skoku między misjami.

### 7. Korelacje: wycinka a lód i morze

Skrypt `05_correlations.py`, lata 2001–2025.

| Para | Poziomy | Bez trendu | Zmiany rok do roku |
|---|---|---|---|
| utrata koron a lód Arktyki (wrzesień) | −0,63 | −0,19 | −0,34 (p = 0,10) |
| utrata koron a poziom mórz | +0,86 | +0,17 | +0,13 |
| utrata koron a masa Grenlandii | −0,85 | −0,10 | +0,04 |
| **kontrola:** produkcja płyt a lód Arktyki | −0,91 | −0,38 | −0,06 |
| **kontrola:** produkcja płyt a poziom mórz | +0,97 | −0,54 | −0,17 |
| temperatura globalna a poziom mórz | +0,93 | +0,49 | +0,44 (p = 0,013) |
| El Niño a przyrost CO₂ rok później | +0,19 | +0,34 | +0,38 (p = 0,001) |
| emisje kopalne a roczny przyrost CO₂ | +0,78 | +0,15 | +0,05 |

Produkcja płyt meblowych „przewiduje" topnienie Arktyki lepiej niż wycinka. To pokazuje, ile warte są korelacje na surowych poziomach. Związki, które przetrwały wszystkie trzy testy: temperatura i poziom mórz oraz El Niño i roczny przyrost CO₂.

Ostatnie dwa wiersze są ważne dla obu stron sporu. Z roku na rok przyrost CO₂ wiąże się z El Niño wyraźniej niż z emisjami (r = 0,38, czyli około 14% zmienności; reszta pozostaje niewyjaśniona). Emisje widać dopiero w skali dekad: średni przyrost wzrósł z 0,82 ppm/rok w latach 60. do 2,53 ppm/rok w ostatniej dekadzie.

### 8. Net zero

**Kto ma cel.** Wg Net Zero Tracker (raport Stocktake 2026; liczby cytowane, nie liczone tutaj): 137 ze 198 krajów i terytoriów ma cel net zero lub podobny. Obejmują one co najmniej 76% światowych emisji gazów cieplarnianych, przy czym do tej liczby wliczono także cele dopiero proponowane. 73% celów jest zapisanych w prawie lub dokumencie rządowym. Każdy członek G20 poza USA ma cel (Chiny 2060, Indie 2070). Rząd federalny USA wycofał swój cel w 2025. Osiągnięcie neutralności deklarują trzy kraje: Bhutan, Gabon i Surinam, wszystkie dzięki pochłanianiu przez własne lasy.

**Co się stało z emisjami krajów z celem.** Policzone tutaj: status celu (Net Zero Tracker za Our World in Data, 193 kraje) połączony z emisjami CO₂ z paliw kopalnych. Skrypt `06_net_zero_outcomes.py`. Cel z rokiem docelowym 2040 lub późniejszym liczę jako długoterminowy.

| Status celu długoterminowego | Kraje | Udział w emisjach świata | Zmiana emisji od 2015 |
|---|---|---|---|
| zapisany w prawie | 34 | 16,4% | −10,3% |
| w dokumencie rządowym (m.in. Chiny, Indie, Japonia) | 61 | 52,8% | +20,9% |
| deklaracja | 17 | 5,0% | +28,0% |
| brak celu (głównie USA) | 5 | 13,3% | −5,5% |

- Kraje z celem w prawie obniżają emisje, ale 24 z 31 (te z emisją co najmniej 5 Mt) osiągnęło szczyt emisji przed 2015. Wielka Brytania w 1972, Francja w 1973, Niemcy w 1979, Rosja w 1989. Spadek zaczął się dekady przed ustawami o net zero.
- Kraje bez celu też obniżyły emisje (−5,5%).
- **Tych liczb nie wolno czytać jako dowodu, że cel działa albo nie działa.** Plik nie zawiera dat przyjęcia celów, więc nie da się porównać tempa przed i po. To jest opis, nie test przyczyny.

**Czy ktoś już doszedł do celu.**

- Trzy kraje deklarujące osiągnięcie nadal emitują: Bhutan 1,84 Mt CO₂ rocznie (w 2015: 1,44), Gabon 4,53 Mt, Surinam 2,66 Mt. Lasy zajmują w nich 70%, 91% i 94% powierzchni (FAO). Bilansują emisje pochłanianiem lasu; deklaracje są własne, bez zewnętrznej weryfikacji. Razem to 0,02% emisji świata.
- Żaden duży emitent nie jest blisko zera **w emisjach CO₂ z paliw kopalnych**. Piętnaście krajów najdalej poniżej własnego szczytu (wszystkie z emisją co najmniej 20 Mt, w kolejności):

| Kraj | Szczyt | Zmiana od szczytu | Zmiana „skonsumowanych" od 1990 | Ton CO₂ na osobę |
|---|---|---|---|---|
| Ukraina | 1986 | −81% | −69% | 3,6 |
| Rumunia | 1988 | −69% | −53% | 3,3 |
| Korea Północna | 1988 | −68% | brak danych | 2,3 |
| Bułgaria | 1986 | −62% | −44% | 5,0 |
| Dania | 1996 | −61% | −21% | 4,1 |
| Czechy | 1985 | −57% | −38% | 7,3 |
| Syria | 2008 | −56% | brak danych | 1,1 |
| Finlandia | 2003 | −56% | −48% | 5,2 |
| Węgry | 1979 | −56% | −37% | 4,0 |
| Szwecja | 1971 | −55% | −44% | 3,8 |
| Grecja | 2006 | −53% | −28% | 5,4 |
| Wielka Brytania | 1972 | −53% | −26% | 4,6 |
| Białoruś | 1987 | −52% | −4% | 5,9 |
| Słowacja | 1985 | −51% | −52% | 5,2 |
| Francja | 1973 | −51% | −18% | 3,8 |

  Średnia świata to 4,74 tony na osobę, więc większość liderów redukcji jest w okolicach średniej światowej, nie blisko zera. Jedenaście z piętnastu miało szczyt w latach 1971–1988, cztery później (Dania 1996, Finlandia 2003, Grecja 2006, Syria 2008). Przyczyn spadków ten projekt nie badał.
- **Nierówna miara, do naprawy:** trzy kraje „z osiągniętym celem" liczą bilans razem z pochłanianiem lasów, a tabela wyżej pokazuje same emisje z paliw kopalnych, bez pochłaniania przez lądy i bez innych gazów. Uczciwe porównanie wymaga bilansu netto dla wszystkich krajów (otwarta sprawa nr 3).

**Czy widać to w powietrzu i w temperaturze.**

- 34 kraje z celem w prawie obniżyły emisje od 2015 łącznie netto o 736 Mt, czyli o 1,9% emisji świata (dwa z nich wciąż zwiększają emisje; suma obejmuje też Rosję i Ukrainę).
- Przeliczone na atmosferę to o 0,046 ppm mniejszy roczny przyrost CO₂. Średni przyrost w ostatniej dekadzie to 2,53 ppm rocznie, a naturalne wahania rok do roku to ±0,49 ppm. Efekt jest dziesięć razy mniejszy od tych wahań, więc w pomiarach go nie widać.
- W tym samym czasie reszta świata zwiększyła emisje o kilka razy więcej, więc przyrost CO₂ w powietrzu nie zwolnił: 2,38 ppm/rok w latach 2010–2019 i 2,53 w latach 2016–2025 (okresy częściowo się nakładają).
- Temperatura: nie ma czego mierzyć. CO₂ miesza się w całej atmosferze, więc kraj, który tnie emisje, nie dostaje własnego chłodniejszego powietrza. To rozumowanie, nie test z tego projektu.

**Emisje świata.**

- Paliwa kopalne: 22,8 Gt CO₂ (1990) → 35,5 (2015, porozumienie paryskie) → 39,0 (2025). Od 2015 **+9,9%**.
- Spośród 134 krajów z emisją co najmniej 5 Mt: 56 wyraźnie obniża (29,3% emisji świata), 55 wciąż zwiększa (53,4%), 23 pomiędzy.
- Od 2015: suma cięć −1 819 Mt (USA −331, Japonia −258, Niemcy −225, Wielka Brytania −103), suma wzrostów +5 226 Mt (Chiny +2 476, Indie +973).
- Emisje wytworzone w kraju a „skonsumowane" (z importem towarów), 1990 → 2024:

| | Wytworzone | Skonsumowane |
|---|---|---|
| Wielka Brytania | −47,2% | −25,9% |
| Niemcy | −45,6% | −37,0% |
| UE-27 | −37,7% | −25,2% |
| Polska | −26,0% | −14,5% |
| USA | −4,3% | +7,8% |
| Chiny | +398% | +361% |

- PKB w górę i emisje w dół w latach 2005–2022: 42 ze 114 krajów (29 także po uwzględnieniu importu). To 24,8% emisji świata.
- Test z 2020: emisje spadły o 5,3%, a przyrost CO₂ w atmosferze prawie nie drgnął (2,48 → 2,34 ppm). Jednoroczne cięcie tej wielkości ginie w zmienności pogodowej.
- Arytmetyka: żeby CO₂ przestał rosnąć **dziś**, emisje musiałyby spaść o około 49%. Jak pochłanianie zachowa się później, to już rozumowanie, nie pomiar.

## Zgodność z wydawcami danych

Powierzchnia lasów, ranking krajów, pozyskanie drewna, utrata koron i udział emisji zostający w powietrzu zgadzają się z liczbami publikowanymi przez FAO, GFW i Global Carbon Budget. Znane różnice:

| Wielkość | Tu | U wydawcy | Powód |
|---|---|---|---|
| zmiana netto lasów 2015–2025 | −4,07 mln ha/rok | −4,12 | plik pobrany z bieżącej platformy, po korektach |
| wylesianie 2015–2025 | 8,5–9,5 mln ha/rok | 10,9 | FAO uzupełnia kraje, które nie podały danych |
| trend altymetryczny | 3,23 mm/rok | 3,17 | inna metoda dopasowania |

## Otwarte sprawy

1. Lokalny efekt wycinki na surowych pikselach MODIS (para: wycięte i nietknięte), na temperaturze powietrza i na faktycznej wycince w czasie.
2. Wymiana tlenu z oceanem: potrzebna cytowana wartość, żeby zawęzić podział lądy / oceany.
3. Net zero: bilans netto każdego kraju (emisje minus pochłanianie przez lądy wg raportów krajowych), żeby mierzyć wszystkich jedną miarą. Daty przyjęcia celów (dane za formularzem), żeby porównać tempo emisji przed i po. Oceny skutków konkretnych polityk.
4. Lądolody: przerwa między misjami i krótki okres; warto dodać niezależne źródło (altimetria lodu).
5. Związek CO₂ z temperaturą: nietestowany.
6. Błędy trendów nie uwzględniają autokorelacji, więc są zaniżone.
7. Licencje, stan na 21 grudnia 2026. Potwierdzone na stronie wydawcy: bazy statystyczne FAO (FAOSTAT i FRA) są na licencji CC BY 4.0 z dodatkowymi warunkami FAO dla baz danych (https://www.fao.org/contact-us/terms/db-terms-of-use/en/); NSIDC wymaga cytowania zbioru i podaje, że większość jego danych jest w domenie publicznej; PSMSL prosi o cytowanie i nie podaje licencji. **Niepotwierdzone:** Global Forest Watch / UMD i GFZ GravIS (strony z warunkami nie dały się odczytać), dlatego na stronie są z nich tylko sumy i lista dziesięciu krajów, a tabele krajowe GFW w `data/processed/` mogą wymagać usunięcia. Wpisy licencji w `manifest.json` pokazują stan z dnia pobrania. Surowe pliki nie są w repozytorium. Dane Net Zero Tracker są na licencji niekomercyjnej (CC BY-NC 4.0). Do zrobienia: pełne cytowania w brzmieniu, o które prosi każdy wydawca.

## Źródła danych

NOAA GML (CO₂), rdzenie lodowe Law Dome (Etheridge i in., wydanie 2010, NOAA World Data Center for Paleoclimatology), Scripps O₂ Program (CC BY 4.0), FAO Global Forest Resources Assessment 2025, FAOSTAT, Global Forest Watch / UMD GLAD, Our World in Data i Global Carbon Budget 2026 (emisje), Copernicus ERA5 za Our World in Data (temperatura krajów), Met Office HadCRUT5, NOAA CPC (El Niño), NSIDC Sea Ice Index v4, PSMSL, NOAA Laboratory for Satellite Altimetry, GFZ GravIS (doi:10.5880/COST-G.GRAVIS_02_L3_ICE), Net Zero Tracker za Our World in Data (CC BY-NC 4.0), Duveiller i in. 2018 (doi:10.1038/sdata.2018.14, CC0), Natural Earth. Dokładne adresy, daty pobrania i licencje: `data/raw/manifest.json`.

## Jak odtworzyć

Python 3.14, pakiety: pandas, numpy, scipy, statsmodels, openpyxl, requests, pycountry. Pobrane pliki są traktowane jako niezaufane, stąd przełącznik `-I`. Polecenia uruchamiane z tego folderu:

```
python -X utf8 scripts/fetch_raw.py
python -I -X utf8 scripts/01_carbon_budget.py
python -I -X utf8 scripts/02_forests_fao.py
python -I -X utf8 scripts/02b_forests_satellite.py
python -I -X utf8 scripts/03_wood_use.py
python -I -X utf8 scripts/04_ice_sealevel.py
python -I -X utf8 scripts/05_correlations.py
python -I -X utf8 scripts/06_net_zero_outcomes.py
python -I -X utf8 scripts/07_local_temperature.py
python -I -X utf8 scripts/08_export_site_data.py [folder assets/js strony]
```

Skrypty 05 i 06 czytają wyniki skryptów 01–04, więc kolejność ma znaczenie. Pobranie surowych danych to około 190 MB.

Skrypt 08 niczego nie liczy od nowa: zbiera serie i liczby z plików wynikowych do `data/processed/site_research_data.json`, a z podanym folderem zapisuje też `research-data.js` dla strony. Wykresy i liczby pomiarowe w tekście strony (znaczniki `data-n`) czytają ten jeden plik, więc nie mogą się rozjechać. Lata, progi i stałe przeliczeniowe są w tekście strony wpisane ręcznie. Skrypt zatrzymuje się z błędem, gdy coś się nie zgadza (liczba krajów na wykresie rozrzutu inna niż w korelacji, brakująca liczba, inny układ pliku z rdzeni lodowych). Ręcznie przepisane są też trzy liczby na karcie projektu na stronie głównej (49%, −4,7%, +9,9%).

Dwie różnice między stroną a tym plikiem, obie celowe: temperatura globalna na stronie jest liczona względem średniej 1850–1900 tej samej serii HadCRUT5, a CO₂ na osi czasu to Mauna Loa (427 ppm w 2025), nie średnia globalna NOAA (425,63 ppm).
