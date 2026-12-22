# faker_plus

Generate real first names, last names and full names from **231 ISO 3166-1 locales** in Python, JavaScript/TypeScript, Go, Rust and C++17. Each package runs offline using its language's standard library. The same generator supplies all five with native names and ASCII spellings.

**Live Demo:** https://morhpanel.github.io/FakerPluss/

## Data

| Preset | Given names | Surnames | Locales |
| --- | ---: | ---: | ---: |
| Lite, bundled | 345,280 | 135,838 | 231 |
| Full, loaded explicitly | 1,872,903 | 2,179,297 | 231 |

The full dataset contains **762,411 unique given names** and **1,281,818 unique surnames** across countries after case and Unicode normalization. Table totals count each occurrence in a different locale. See the [manifest](data/manifest.json) for individual country counts and the exact deduplication rules.

**Lite** takes the first 1,000 entries from each male, female, unisex and surname list, preserving source order. Short lists stay short. The combined lite data is about 4.2 MiB. **Full** uses the shared [UTF-8 dataset](data/faker_plus.full.tsv) of about 35 MiB. Distribute that file separately for backend deployments. The examples below use paths relative to the repository root.

## API conventions

- `MIXED` picks a locale uniformly from those with the requested gender. Both parts of a full name come from that one locale. `locales()` lists actual codes; `stats(MIXED)` sums entries.
- `Any` samples uniformly across all given-name entries in the selected locale. `Male`, `Female` and `Unisex` select individual lists. An unavailable group or locale produces an error. The libraries never silently substitute a different gender.
- Native mode retains the dataset spelling. Set `ascii` to `true` to select the precomputed Latin spelling. The source can include native and romanized entries. Transliteration is approximate, especially for names with multiple readings.

## Python

Python 3.11+. Install from the local package with `python -m pip install ./packages/python`. Module functions use the bundled preset.

```python
import faker_plus as fp

print(fp.first_name(fp.Locale.CN, fp.Gender.FEMALE, native=True))
print(fp.last_name("KR", ascii=True))
print(fp.full_name("FR", fp.Gender.ANY, ascii=True))
print(len(fp.locales()), fp.stats("US"))

full = fp.Faker("data/faker_plus.full.tsv")
print(full.stats(fp.Locale.MIXED))
```

## JavaScript and TypeScript

Install with `npm install ./packages/js`. The package includes ESM, TypeScript declarations and separate locale exports.

```ts
import { Faker, Gender, Locale, fullName, stats } from "faker-plus";

console.log(fullName(Locale.BR, Gender.Any, true));
console.log(stats("MIXED"), new Faker().locales().length);
```

For a browser bundle with just two locales, import the core and the selected rows. The root entry imports every lite locale.

```ts
import { Faker, Gender } from "faker-plus/core";
import jp from "faker-plus/locales/JP";
import kr from "faker-plus/locales/KR";

const small = new Faker([jp, kr]);
console.log(small.firstName("JP", Gender.Female), small.lastName("KR", true));
```

For Node, load the full dataset directly into the core:

```js
import { readFileSync } from "node:fs";
import { Faker } from "faker-plus/core";

const full = new Faker(readFileSync("data/faker_plus.full.tsv", "utf8"));
console.log(full.stats("US"));
```

## Go

Go 1.22+. In a consuming module, use `require faker_plus v0.0.0` and `replace faker_plus => ./packages/go`, adjusting the relative path as needed.

```go
package main

import (
    "fmt"
    fp "faker_plus"
)

func main() {
    f := fp.New()
    fmt.Println(f.FirstName(fp.CN, fp.Female, false))
    fmt.Println(f.LastName(fp.KR, true))
    fmt.Println(f.FullName(fp.MIXED, fp.Any, false))
    fmt.Println(len(f.Locales()))
    full, err := fp.Load("data/faker_plus.full.tsv")
    if err != nil {
        panic(err)
    }
    fmt.Println(full.Stats(fp.US))
}
```

## Rust

Add `faker_plus = { path = "packages/rust" }` under `[dependencies]`. The default generator borrows embedded data. Keep the input string alive while using a full generator.

```rust
use faker_plus::{locales::*, Faker, Gender};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut f = Faker::new();
    println!("{}", f.first_name(CN, Gender::Female, false)?);
    println!("{}", f.last_name(KR, true)?);
    println!("{}", f.full_name(MIXED, Gender::Any, false)?);
    let data = std::fs::read_to_string("data/faker_plus.full.tsv")?;
    let full = Faker::from_data(&data)?;
    println!("{} {:?}", full.locales().len(), full.stats(US)?);
    Ok(())
}
```

## C++17

Use `add_subdirectory(packages/cpp)` and `target_link_libraries(your_target PRIVATE faker_plus)` in CMake. `first_name`, `last_name` and `locales` return string views backed by the generator. Keep the generator alive while using those views.

```cpp
#include "faker_plus.hpp"
#include <iostream>

int main() {
    using namespace faker_plus;
    Faker f;
    std::cout << f.first_name(Locale::CN, Gender::Female) << '\n';
    std::cout << f.last_name(Locale::KR, true) << '\n';
    std::cout << f.full_name(Locale::MIXED, Gender::Any) << '\n';
    auto full = Faker::load("data/faker_plus.full.tsv");
    std::cout << full.locales().size() << ' ' << full.stats(Locale::US).first << '\n';
}
```

## Regeneration and verification

Edit [the generator](builder/codegen.py) and [templates](builder/templates), then regenerate. The builder uses Python 3.12+, `raw/iso.csv`, the locale JSON files, the manifest and a TypeScript compiler. The compiler is a development dependency. `npm install --prefix packages/js` provides TypeScript 5.9.3 if it is unavailable locally. The generator also accepts `--tsc` with an executable path.

```text
python builder/codegen.py
python -m unittest discover -s tests -v
python -m unittest discover -s packages/python/tests -v
node packages/js/test.mjs
go -C packages/go test ./...
cargo test --manifest-path packages/rust/Cargo.toml
cmake -S packages/cpp -B build/cpp
cmake --build build/cpp --config Release
ctest --test-dir build/cpp -C Release --output-on-failure
```

The full-data tests use this repository's shared TSV. Each row contains a country code followed by male, female, unisex and surname fields. A pipe separates entries; `native~ascii` stores both spellings when needed. The loaders expect generator-produced data.

## Sources and licensing

See [dataset provenance and terms](builder/README.md) before redistribution. The source collections have different attribution and redistribution conditions. [AnyAscii 0.3.3](https://github.com/anyascii/anyascii) supplied the character mappings in `builder/folding.json`, reduced to ASCII letters under the [ISC license](builder/AnyAscii-LICENSE.txt). The generator adds a few Arabic and Hebrew mappings. `builder/readings.json` supplies the first recorded Japanese and Korean reading for selected names from the CC0 Popular Names by Country dataset. Other names use character-based folding.
