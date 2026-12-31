# bloodstack-i18n

Internationalization for **Blood Lang**, written in pure Blood: locale
catalogs loaded from JSON, translation lookup with a fallback chain,
plural rules, interpolation, and number, date, time, and currency
formatting for `id-ID` and `en-US` (with generic rules for other
locales). No FFI and no dependencies — one package, one binary.

## Install

```bash
blood pkg add bloodstack_i18n
```

Or vendor the package and add it as a path dependency in `package.blood`.

## Quick start

```blood
namespace app

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {
    let t = bloodstack_i18n.Translator.new("en-US")
    let loaded = t.add_json("id-ID",
        "{\"hello\": \"Halo, {name}!\", \"cart\": {\"items\": {\"other\": \"{count} barang\"}}}")
    if loaded is .Err(msg) { std.sys.Stdio.write_out("catalog error: ${msg}\n")? }

    let p = bloodstack_i18n.params()
    p.insert("name", "Ana")
    std.sys.Stdio.write_out("${t.tr("id-ID", "hello", p)}\n")?        // Halo, Ana!
    std.sys.Stdio.write_out("${t.plural("id-ID", "cart.items", 2500, bloodstack_i18n.params())}\n")?
    // 2.500 barang
}
```

Inside this package the `bloodstack_i18n.` prefix can be dropped, as in
`main.blood`.

## Catalogs

A catalog is a JSON object of message strings. Nested objects and
arrays flatten into dot keys, so the file in `locales/en.json`:

```json
{
  "hello": "Hello, {name}!",
  "cart": {
    "items": {
      "one": "{count} item in your cart",
      "other": "{count} items in your cart"
    }
  },
  "only_en": "Only in English"
}
```

gives the keys `hello`, `cart.items.one`, `cart.items.other`, and
`only_en`. String escapes (`\n`, `\"`, `\\`, `\uXXXX`, surrogate pairs)
are decoded. Number, boolean, and null leaves carry no message text and
are skipped. Malformed JSON returns `Result.Err` with a position, never
a panic.

Ways to load messages:

| Call | Effect |
|---|---|
| `t.add_json(locale, json)` | Parse and merge a JSON catalog; returns the entry count |
| `t.add_catalog(locale, entries)` | Merge a `Map<str, str>` of flat keys |
| `t.add_entry(locale, key, value)` | Set one message |
| `parse_catalog(json)` | Parse JSON into flat entries without a translator |
| `t.to_json(locale)` / `catalog_to_json(entries)` | Entries back out as pretty JSON |

Loading the same locale twice merges; later entries win. Locale tags
are normalized on the way in: `ID_id` and `id-id` both become `id-ID`
(`normalize_locale`, plus `language_of` and `region_of` helpers).

## Lookup and the fallback chain

`translate(locale, key)` walks a chain built from the requested locale,
any explicit fallbacks, and the default locale, expanding each tag from
specific to general:

```text
id-ID, with fallbacks [ms-MY] and default en-US
  -> id-ID, id, ms-MY, ms, en-US, en
```

So a message present only in the `id` catalog serves `id-ID` readers,
and a message present only in English still reaches them through the
default. A key found nowhere on the chain comes back unchanged, so it
stays visible in the UI instead of rendering blank.

| Call | Result |
|---|---|
| `t.translate(locale, key)` | Message, or the key itself |
| `t.translate_or(locale, key, text)` | Message, or `text` |
| `t.translate_with(locale, key, params)` / `t.tr(...)` | Message with interpolation |
| `t.lookup(locale, key)` | `Option<str>` over the chain |
| `t.has_key(locale, key)` | True when the chain holds the key |
| `t.has_exact(locale, key)` | True only in that exact catalog |
| `t.chain(locale)` | The chain as `Vec<str>` |
| `fallback_chain(locale, default, fallbacks)` | Chain without a translator |
| `Translator.with_fallbacks(default, fallbacks)` | Translator with explicit fallbacks |
| `t.add_fallback(locale)` / `t.set_default(locale)` | Adjust after construction |
| `t.locales()` | Loaded locale tags |

## Interpolation

Three placeholder spellings fill from a `Map<str, str>`:

```text
Hello, {name}!        Hello, {{ name }}!        Hello, %{name}!
```

A placeholder with no matching param stays as written. `\{` and `\}`
produce literal braces. The standalone form is
`interpolate(text, params)`; build params with `params()` and `insert`.

## Plurals

Catalog keys carry a category suffix — `cart.items.one`,
`cart.items.other` — and `t.plural(locale, key, count, params)` picks
the category from the locale's rules, then walks the fallback chain
trying `<key>.<category>`, `<key>.other`, and finally the bare `<key>`
at each step. `{count}` is filled automatically with the locale-formatted
count unless params already hold a `count`.

Categories are `zero`, `one`, `two`, `few`, `many`, and `other`:

| Locale | Rule |
|---|---|
| `id`, `ms`, `ja`, `zh`, `ko`, `th`, `vi`, `lo`, `km`, `my` | `other` for every count |
| `en` and the generic rule | `one` for exactly 1, else `other` |
| `fr`, `pt` | `one` below 2, else `other` |
| `ru`, `uk`, `be`, `hr`, `sr`, `bs`, `pl` | `one` / `few` / `many` by last digits |
| `cs`, `sk`, `ro`, `lt`, `lv` | `one` / `few` (and `zero` for `lv`) |
| `ar` | `zero` / `one` / `two` / `few` / `many` / `other` |
| `ga`, `cy` | `one` / `two` / `few` / `many` (and `zero` for `cy`) |

Indonesian therefore needs only the `other` form, while English needs
`one` and `other`. Fractional counts use `other`, except `fr`/`pt`
below 2. Ask directly with `plural_category(locale, count)` or
`plural_category_f(locale, value)`.

## Number, percent, and currency formatting

| Call | `en-US` | `id-ID` |
|---|---|---|
| `format_number(locale, 1234567.891, 2)` | `1,234,567.89` | `1.234.567,89` |
| `format_int(locale, 1000000)` | `1,000,000` | `1.000.000` |
| `format_percent(locale, 0.125, 1)` | `12.5%` | `12,5%` |
| `format_currency(locale, amount, code)` | `$1,234.50` for USD | `Rp1.234.500` for IDR |

`format_number` rounds half away from zero at the requested decimals
(0–10). Other locales with dotted grouping (`de`, `es`, `it`, `pt`,
`nl`, `da`, `tr`, `vi`) or spaced grouping (`fr`, `ru`, `pl`, `cs`)
follow the same pattern; anything else uses the `en-US` separators.

Currency symbols and default decimals are built in for IDR (`Rp`, 0),
USD (`$`), EUR (`€`), GBP (`£`), JPY (`¥`, 0), KRW (`₩`, 0), SGD
(`S$`), AUD (`A$`), MYR (`RM`), THB (`฿`), CNY (`¥`), and INR (`₹`).
An unknown code renders as `CODE amount`. The amount itself always
follows the locale's separators, negatives put the sign first
(`-$1,234.50`), and `format_currency_decimals` overrides the decimals.

## Date and time formatting

| Call | `en-US` | `id-ID` |
|---|---|---|
| `format_date(locale, 2026, 1, 5)` | `01/05/2026` | `05/01/2026` |
| `format_date_long(locale, 2026, 1, 5)` | `January 5, 2026` | `5 Januari 2026` |
| `format_date_short(locale, 2026, 8, 17)` | `Aug 17, 2026` | `17 Agu 2026` |
| `format_time(locale, 13, 5, 9)` | `1:05:09 PM` | `13.05.09` |
| `format_time_short(locale, 9, 30)` | `9:30 AM` | `09.30` |
| `format_datetime(locale, 2026, 1, 5, 13, 5)` | `01/05/2026 1:05 PM` | `05/01/2026 13.05` |
| `format_datetime_long(...)` | long date plus full time | long date plus full time |

Month and weekday names come in English and Indonesian
(`month_name(locale, month, abbreviated)`,
`weekday_name(locale, weekday, abbreviated)` with 1 = Monday …
7 = Sunday); other locales use the English names with day-first order.
Bare `en` dates use ISO order (`2026-01-05`).

Unix seconds, read as UTC:

```blood
format_unix_date("id-ID", 0)      // 1 Januari 1970
format_unix_datetime("en-US", 0)  // Thursday, January 1, 1970 12:00:00 AM
format_unix_datetime("id-ID", 0)  // Kamis, 1 Januari 1970 00.00.00
```

## Locale negotiation

Pick the best loaded locale for a wish list or an `Accept-Language`
header value. An exact tag wins, then a shared language, then the
default; `q` weights are honored and `q=0` entries are skipped.

```blood
let available = Vec.new<str>()
available.push("en-US")
available.push("id-ID")
negotiate_accept_language("id;q=0.9, en;q=0.5", available, "en-US")  // id-ID
```

`negotiate(requested, available, default)` takes the wish list
directly as `Vec<str>`.

## Example

`blood run` executes `main.blood`, which loads English and Indonesian
catalogs and prints:

```text
Halo, Ana!
Hello, Ana!
1 item in your cart
2,500 items in your cart
2.500 barang di keranjangmu
Only in English
Rp1.234.500
$1,234.50
1.234.567,89
5 Januari 2026
January 5, 2026
Kamis, 1 Januari 1970 00.00.00
id-ID
```

Sample catalog files live in `locales/en.json` and `locales/id.json`.

## Development

```bash
blood check
blood test    # 20 tests
blood run     # example program
```

Requires Blood 0.0.28+. Blood is pre-alpha; APIs may change with the
language.

## License

MIT. See `LICENSE`.
