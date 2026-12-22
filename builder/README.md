# Locale build

Run from the workspace root with Python 3.12 or later. All dependencies are in the standard library.

```text
python -B builder/test_pipeline.py
python -B builder/build.py
python -B builder/audit.py
python -B tests/test_dataset_integrity.py
```

For a cleanup of the existing locale files alone, run `python -B builder/deduplicate.py` followed by `python -B tests/test_dataset_integrity.py`. The cleanup stages every file under `data`, checks the complete set, and updates the manifest and coverage report. `raw/pre-integrity.zip` preserves the dataset immediately before the first strict pass.

`build.py` is the current entry point. The historical `parse_and_dedup.py` command delegates to it. Keep the local `raw` directory: it is ignored by Git. `raw/baseline.zip` is the original `data` directory, including the original manifest and the non-ISO `XK` file. Builds always merge against that fixed baseline. `raw/checksums.csv` inventories the downloaded snapshots and the baseline. After replacing the v3 pickles, names.io, or changing normalization, run `python -B builder/ranked.py` to refresh the two derived CSV files. Missing caches are built automatically.

## Interpretation

The output keeps observed names without a per-country cap. Within a locale, the three given-name groups share one index and surnames have a separate index. Comparison folds case, spaces, selected accents and Latin spelling variants as specified in `manifest.json`. Native scripts remain separate from romanizations. Conflicting gender labels resolve to unisex. `total_*` sums locale entries, `unique_*` counts normalized case-insensitive display names across locales, and `distinct_*_spellings` counts exact strings. `raw_records_processed` counts candidate records presented to the merger, after source-specific aggregation. `coverage.csv` compares the original baseline and current output, including removed codes. The audit checks snapshot hashes, rereads every locale, verifies its code, name filters, group structure, uniqueness and manifest counts, and regenerates the comparison.

Final names contain 2–36 Unicode code points, with a one-character exception for Han ideographs, Hangul syllables, hiragana and katakana letters. Internal hyphens become spaces and apostrophes are removed. Uppercase Roman numerals are rejected before title casing. Two-letter names such as Li and Xi survive in normal casing and take precedence over accented equivalents when both occur. Longer Roman numeral matches need a recognized name spelling listed in the manifest. This heuristic can miss uncommon names. Accent and digraph folding can combine distinct names.

The full build uses one- and two-character entries in `raw/pre-integrity.zip` as a fallback after the other sources. This snapshot contains display spellings and does not retain the original capitalization of every source token.

National statistics take precedence. Within a source, higher counts or better ranks come first. Counts from different sources are not additive. For aggregated sex counts, a share of at least 70% determines the group; mixed or unspecified records go to unisex. A recorded sex from an individual observation is limited evidence. The lists reflect a mix of registration, residence, public representation, birthplace and historical usage. They cannot establish someone's nationality, name origin or gender. Small territories can have very few observations, sometimes only one. No combinations, transliterations or missing-country substitutions are generated.

## Sources and attribution

The inputs have different terms. Review the licences of the underlying data before redistribution, especially attribution and share-alike requirements. An upstream code licence may have different scope from its data.

| Local snapshot under `raw/` | Source and treatment |
| --- | --- |
| `iso.csv`, `countries.csv` | [ISO country list](https://github.com/datasets/country-list) and [country codes](https://github.com/datasets/country-codes). The 249 entries in `iso.csv` form the allowlist. |
| `baseline.zip`, `popular-names`, `name-dataset`, `behind-the-name` | Existing project inputs. The snapshot includes Behind the Name. [Popular names](https://github.com/sigpwned/popular-names-by-country-dataset) supplies localized and romanized fields. Additional [v3](https://github.com/philipperemy/name-dataset) candidates require same-role vocabulary support and a country rank up to 30,000, or names.io support and a country share of at least 10% where a rank is missing. |
| `names.io.zip`, `NameDatabases.zip` | [Debdut](https://github.com/Debdut/names.io/tree/8cad0e5cfcfd09bec48b07d4099379459f78f629), Apache 2.0, used only for vocabulary checks. [smashew](https://github.com/smashew/NameDatabases/tree/4a714a09ed69147c373d9b9f2bce20ef79a63381), Unlicense, selected lists based on the credits and language labels. |
| `ssa.zip`, `census.csv` | US SSA national births 1880–2020 via [hackerb9](https://github.com/hackerb9/ssa-baby-names/blob/master/raw-data/names.zip); US Census 2010 surname frequency table via [CattleBrandABM](https://github.com/masonyoungblood/CattleBrandABM/blob/main/Names_2010Census.csv). The aggregate surname row is excluded. |
| `uk.csv`, `uk-license.md` | [OpenGenderTracking](https://github.com/OpenGenderTracking/globalnamedata/blob/master/assets/uknames.csv), CC BY 3.0, UK public statistical data under OGL. |
| `insee.zip`, `prenoms-2024-dpt_csv.zip`, `noms2008*_txt.zip` | INSEE, [given names through 2024](https://www.insee.fr/fr/statistiques/8894961) and [historical family names](https://www.insee.fr/fr/statistiques/3536630). National and overseas department tables, including historical codes 9A–9E. |
| `rne-cm.csv`, `rne-ma.csv`, `candidatures.csv` | French Ministry of the Interior, [Répertoire national des élus](https://www.data.gouv.fr/datasets/repertoire-national-des-elus-1), 2026-11-20, Licence Ouverte 2.0. Separate counts by region, name and role from municipal councils and assemblies. [Legislative candidates, round one, June 2024](https://www.data.gouv.fr/datasets/candidatures-aux-elections-legislatives-2024), CC0. Excludes combined and expatriate constituencies. |
| `1159669.csv`, `1159670.csv`, `1148808.csv`, `1148811.csv` | Polish PESEL, 2026-01-20, CC0: [first given names](https://dane.gov.pl/pl/dataset/1667) and [current surnames](https://dane.gov.pl/pl/dataset/1681) of living people. Files named by resource ID. Minimum five observations, both sex tables combined. |
| `brasil.gz` | [Brasil.IO, Gênero dos Nomes](https://brasil.io/dataset/genero-nomes/), IBGE data, CC BY-SA 4.0. Only actual spelling counts; alternative spellings and grouped estimates excluded. |
| `damegender/`, `provenance/`, `familyname.csv`, `zanames.csv` | David Arroyo Menéndez, [DameGender snapshot](https://github.com/davidam/damegender/tree/d754edd0375d02471a8ac3a037417e259c58be73/src/damegender/files/names), 573 country tables, including Wikidata and national statistical offices. Country source notes and available terms in `provenance/`. Includes ChineseNames surname counts. Excludes Chinese given-name character frequencies and the incomplete South African A-prefix extract. |
| `se.zip` | [Swedishdata personal names](https://github.com/swedishdata/personal-names/tree/d123ecb2ec91ecd4ceb466691cddfcbe773b764f), cites SCB et al. (2013); no separate repository licence identified. |
| `bios.csv`, `olympics-license` | [Keith Galli, Olympics Dataset](https://github.com/KeithGalli/Olympics-Dataset/blob/40edd502a4ba0fcf93cfc1f278d4b3a41fde9ddb/athletes/bios.csv), Olympedia-derived, MIT repository. Only explicitly delimited used names, with recorded name order. Maps single current teams and separately identified territory birthplaces. |
| `top100.zip` | [Ninble Name Census](https://github.com/Ninble/name-census-top-100/tree/e3eab4280c639055cb7c871edc568b73c18dbc9f), GPLv3. Only official, counted, quality-approved records; profile estimates excluded. |
