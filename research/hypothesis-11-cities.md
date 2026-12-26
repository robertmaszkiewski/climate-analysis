# Hypothesis 11: less concrete and fewer tall buildings mean a cooler place

Written on 26 December 2026, **before any result was computed**. Changes made after
seeing data are listed at the end, with the reason.

## The claim (Robert's question)

The centre of a city is warmer than the same area outside it. The fewer buildings and
the less concrete, the lower the temperature. The fewer tall buildings, the lower too.

It is split into three parts, because they can come out differently:

| | Claim | Refuted if |
|---|---|---|
| 11a | A city is warmer than the open land around it | the mean difference across cities is zero or negative, or its 95% interval includes zero |
| 11b | Within one city, more built-up ground means a warmer place | the mean slope on built-up share is zero or negative, or its interval includes zero |
| 11c | At the same built-up share, taller buildings mean a warmer place | the mean slope on building height is zero or negative, or its interval includes zero |

Day and night are judged separately. "Supported" needs both. If only one passes, the
verdict is "partly" and says which one. A negative result is reported in the same size.

## Two measurements, never mixed

1. **Surface temperature** from the MODIS satellite sensor (roofs, roads, tree tops), 1 km,
   clear sky only. Covers every city the same way. Tests 11a, 11b and 11c.
2. **Air temperature** at weather stations (NOAA GHCN-Daily, daily minimum and maximum).
   This is what people feel. Tests 11a and 11b. Stations rarely stand among tall
   buildings, so they are not used for 11c.

## Fixed choices

- **Cities:** the most populous urban centre of every country, if it has at least one
  million people. Urban centres are connected cells of class 30 in GHS-SMOD 2020. No city
  is added or removed by hand.
- **Buildings:** GHS-BUILT-S 2020 (built-up surface) and GHS-BUILT-V 2020 (built-up volume),
  1 km. Built-up share = surface / cell area. Mean building height = volume / surface.
- **Open land around a city:** rural cells (GHS-SMOD class 11 to 13) with under 5% built-up,
  up to 50 km from the edge of the urban centre, within 100 m of its median elevation.
  Water cells are left out everywhere.
- **Year for the satellite:** 2019. It sits between the building heights (2018) and the
  built-up area (2020), before the lockdowns. Aqua satellite, about 13:30 and 01:30.
- **Satellite average:** for every 8-day composite, each cell minus the mean of the open
  land in the same composite; then the mean over the year. A composite counts only if at
  least 30% of the open-land cells are visible.
- **Which cells and composites count:** a city needs at least 30 open-land cells and 12 usable
  composites; a cell needs a reading in at least 30% of the usable composites.
- **Slopes (11b, 11c):** one regression per city, on cells with at least 5% built-up inside the
  urban centre or up to 10 km from its edge:
  difference = a + b x built-up share + c x building height + d x elevation.
  Then the mean of b and of c across cities. Every city counts once.
- **Stations:** 2018 to 2020. City station: inside an urban centre, at least 20% built-up in
  its 1 km cell. Partner: a rural cell, under 5% built-up, up to 50 km away, up to 100 m
  higher or lower. Differences are corrected by 6.5 degC per km of height and use only days
  on which both stations reported. A pair needs at least 600 common days. Pairs are averaged
  per city station, then per urban centre, so each urban centre counts once.
- **Slope in the air (11b):** all pairs of stations up to 50 km apart and 100 m in height with
  at least one station in an urban centre: temperature difference against difference in
  built-up share, line through zero, each urban centre with the same total weight.
- **Interval:** 95%, bootstrap over cities (10,000 draws, fixed seed).

## Known limits, stated in advance

- Surface contrasts are larger than air contrasts and must not be quoted as "how much
  hotter you feel".
- A satellite sees roofs and tree tops from above, not the shaded street.
- Tall districts also differ in greenery, traffic and air conditioning. The regression does
  not separate those, so 11c is about places with tall buildings, not proof that height
  itself is the cause.
- In dry regions the open land is bare and hot by day, so a city can be cooler than it.

These rules were made more precise at 17:08 UTC the same day, still before the first result.

## Changes made after seeing data

The claims, the refuting results and the fixed choices above were not changed. Added after
the first result, and to be read as such:

- **Robustness checks for 11b and 11c** (`CHECKS` in `scripts/10_city_heat.py`): cells inside the
  urban centre only; distance from the centre held equal; density of the surroundings held
  equal; both; built-up share without height. They are reported as ranges next to the main result.
- **Charts by steps** of built-up share and of height, and tall against low districts.
- **Stations split** by building height around the city station (10 m) and into US and other.
- **A repair:** some satellite dates are published in two processing versions. Only the later
  one is now used. The results did not change in any published digit.

## Result (26 December 2026)

125 cities, 1,861,013 cells, 46 composites; stations: 112 urban centres at night, 106 by day.
Mean and 95% interval, in degrees C.

| | Day | Night | Verdict |
|---|---|---|---|
| 11a, surface | +1.11 [0.63, 1.60] | +1.33 [1.18, 1.48] | supported |
| 11a, air | +0.10 [-0.06, 0.28] | +1.03 [0.80, 1.27] | **partly: night only** |
| 11b, surface, per 10 points of built-up share | +0.53 [0.44, 0.63] | +0.16 [0.14, 0.19] | supported |
| 11b, air, per 10 points | +0.05 [-0.00, 0.10] | +0.35 [0.27, 0.44] | **partly: night only** |
| 11c, surface, per 5 m of height | -0.03 [-0.15, 0.09] | +0.53 [0.47, 0.59] | **partly: night only** |

What the later checks add:

- 11b holds in every variant, but its size depends on the variant: +0.29 to +0.55 by day,
  +0.04 to +0.41 at night.
- 11c at night holds in every variant and halves when the density of the surroundings is held
  equal (+0.24 to +0.53). By day no variant is above zero (-0.35 to -0.03).
- 41 of 125 cities are cooler than the open land by day, 9 at night.

