# bloodstack-i18n

Internationalization for **Blood Lang**, written in pure Blood: locale
catalogs loaded from JSON or gettext PO/MO files, translation lookup
with a fallback chain, plural rules, interpolation, and number, date,
time, and currency formatting for `id-ID` and `en-US` (with generic
rules for other locales). No FFI and no dependencies — one package,
one binary.

## Install

```bash
blood pkg add github:0xLulzSec/bloodstack-i18n@v0.2.0 --name bloodstack_i18n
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

## Gettext PO and MO catalogs

PO text and MO binary catalogs load into the same translator, with
`msgctxt` contexts and plural selection driven by each catalog's own
`Plural-Forms` header:

```blood
let loaded = t.add_po("id-ID", po_text)     // Result<u64, str>, entry count
let loaded_mo = t.add_mo("ru", mo_bytes)    // Vec<u8> read from a .mo file

t.gettext("id-ID", "Hello, {name}!")                       // Halo, {name}!
t.pgettext("id-ID", "menu", "File")                        // Berkas
t.pgettext("id-ID", "verb", "File")                        // Mengajukan
t.ngettext("id-ID", "{count} file", "{count} files", 3)    // {count} berkas
t.npgettext("ru", "menu", "thing", "things", 2)            // context + plural
```

Lookups walk the same fallback chain as `translate`. An entry found
nowhere on the chain comes back as its msgid (for plurals, the
singular at `n = 1` and the plural form at every other count), so
untranslated text stays visible instead of rendering blank.

The PO parser handles the header entry, `msgctxt`, `msgid_plural`
with `msgstr[n]` forms, multiline strings, C escapes (`\n`, `\t`,
`\"`, octal, hex), translator comments (`#`), extracted comments
(`#.`), `#,` flags, `#:` references, `#|` previous-untranslated
records (also `#~|` after obsolete entries), and `#~` obsolete
entries. Fuzzy, obsolete, and untranslated entries stay in the parsed
catalog for inspection but never serve a lookup, matching what a
compiled MO catalog contains; an obsolete entry never shadows a live
entry with the same msgid. Duplicate live entries, a repeated
`msgstr`, and more plural forms than the header declares are errors,
as with msgfmt. Malformed input returns `Result.Err` with a line
number, never a panic. Header keys are matched case-insensitively.
PO text passed as a Blood `str` is UTF-8; `parse_po_bytes` /
`t.add_po_bytes` accept raw bytes and transcode the declared
charset (UTF-8, US-ASCII, ISO-8859-1, or windows-1252), and MO
catalogs are decoded with their declared charset the same way. A
header naming any other charset is rejected with an error.
`catalog.to_po()` writes a catalog back out as PO text (comments,
references, flags, previous records, and obsolete entries included)
that parses back to the same lookups.

The MO reader accepts little- and big-endian files, validates the
magic number, revision, string tables, and NUL terminators, and
decodes contexts (`context\x04msgid`) and NUL-separated plural
originals and translations. `catalog.to_mo()` compiles a parsed
catalog back to MO bytes — originals sorted, fuzzy, obsolete, and
untranslated entries left out.

| Call | Result |
|---|---|
| `parse_po(text)` | `Result<PoCatalog, str>` |
| `parse_mo(bytes)` | `Result<PoCatalog, str>` from `Vec<u8>` |
| `t.add_po(locale, text)` / `t.add_mo(locale, bytes)` | Merge into a translator; entry count |
| `t.add_gettext_catalog(locale, catalog)` | Merge an already-parsed catalog |
| `t.gettext(locale, msgid)` | Message, or the msgid itself |
| `t.pgettext(locale, context, msgid)` | Context-scoped lookup |
| `t.ngettext(locale, singular, plural, n)` | Plural form chosen by the header rule |
| `t.npgettext(locale, context, singular, plural, n)` | Context plus plural |
| `catalog.translate(msgid)` / `catalog.translate_context(ctx, msgid)` | `Option<str>` on one catalog |
| `catalog.translate_plural(singular, n)` | `Option<str>` plural form |
| `catalog.find(msgid)` / `catalog.find_in_context(ctx, msgid)` | The `PoEntry`, fuzzy and obsolete included |
| `catalog.header_value(key)` / `catalog.language()` / `catalog.charset()` | Header access |
| `catalog.nplurals()` / `catalog.plural_index(n)` | The header plural rule |
| `catalog.to_mo()` | Compiled MO bytes |
| `catalog.to_po()` | PO text that parses back to the same catalog |
| `parse_po_bytes(bytes)` / `t.add_po_bytes(locale, bytes)` | PO bytes, transcoded from the declared charset |
| `entry.extracted_comments()` / `entry.previous_id()` | `#.` comments and `#|` previous msgid |

Singular entries (and the first form of plural entries) also merge
into the plain message catalog under their msgid (context entries
under `context\x04msgid`), so `translate()` finds them too. Loading
a second gettext catalog into the same locale merges it — later
entries win — instead of replacing the first. A plural entry is
usable when any form is translated, even if form 0 is empty, and
`to_mo()` pads plural forms to the declared `nplurals`.

### Plural-Forms expressions

The header expression is evaluated as written — the C subset used in
`Plural-Forms`: `n`, integer literals, parentheses, unary `!`, `-`,
`+`, and `~`, `*` `/` `%`, `+` `-`, `<<` `>>`, comparisons, bitwise
`&` `^` `|`, `&&`, `||`, and `?:`, with C precedence.
Division and remainder by zero yield 0, and the result is clamped
into `0..nplurals-1`. A catalog with no `Plural-Forms` header uses
the gettext default, `nplurals=2; plural=(n != 1)`. The pieces are
also available on their own: `parse_plural_forms(value)`,
`PluralForms.index(n)`, and `eval_plural_expression(expr, n)`.

Indonesian declares one form for every count
(`nplurals=1; plural=0;`), while Russian declares three with a
digit-based rule; both are exercised by the fixture catalogs in
`fixtures/id.po` and `fixtures/ru.po`, alongside hex-encoded MO
fixtures (`fixtures/id.mo.hex`, `fixtures/id-be.mo.hex`) that the
tests decode and read.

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
Berkas
{count} berkas
id-ID
```

Sample catalog files live in `locales/en.json` and `locales/id.json`;
gettext fixtures live in `fixtures/`.

## Known limits

- Catalog charsets beyond UTF-8, US-ASCII, ISO-8859-1, and
  windows-1252 (for example ISO-8859-2 or UTF-16) are rejected.
- Plural categories cover the languages in the table above; other
  languages use the generic one/other rule. Date and time names are
  English and Indonesian only, number grouping is the generic
  3-digit pattern (no `en-IN` lakh grouping), and currency symbols
  cover the codes listed above.
- `catalog.to_mo()` writes no hash table (readers do not need one)
  and `catalog.to_po()` writes one-line strings without wrapping.
- Locale negotiation matches on language when no exact tag matches;
  script subtags (`zh-Hant` vs `zh-Hans`) are not distinguished
  beyond exact-tag matching.

## Development

```bash
blood check
blood test    # 44 tests
blood run     # example program
```

Requires Blood 0.0.28+. Blood is pre-alpha; APIs may change with the
language.

## License

MIT. See `LICENSE`.
