# bloodstack-i18n

Internationalization for **Blood Lang**, written in pure Blood: locale
catalogs loaded from JSON or gettext PO/MO files, translation lookup
with a fallback chain, hand-coded plural rules modelled on CLDR
categories (unpinned; see `cldr_rules_version()` below),
interpolation, exact
decimal money formatting, and number, date, time, and time-zone
conversion for `id-ID` and `en-US` (with generic rules for other
locales). No FFI and no dependencies — one package.

## Install

No release tag exists yet for this package (local development version 0.3.0), so there is no pinned `blood pkg add github:…@vX.Y.Z` install to copy today. Clone the repository next to your project and vendor it as a path dependency in `package.blood`:

```blood
Dep { name: "bloodstack_i18n", source: .Path { path: "../bloodstack-i18n" }, caps: [] }
```

Path dependencies must be workspace members: put a `workspace.blood`
at the common ancestor of your project and the clone, declaring both
(a bare `../bloodstack-i18n` path dependency without it is refused by the
toolchain):

```blood
Workspace {
    members: ["app", "bloodstack-i18n"]
    toolchain: "0.0.28"
}
```

That is, `app/` (your project; replace `app` with its directory name)
sits next to `bloodstack-i18n/` under that ancestor, and the `Dep` above goes in
`app/package.blood`. If your layout differs, adjust the member names
and the `Dep` path together so both still resolve to workspace members.

See `examples/package.blood` for a runnable consumer manifest.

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
`examples/main.blood`.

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
are validated against the JSON grammar and skipped; they never delete
an earlier entry (`remove_entry` does that explicitly). Duplicate
keys, flattening collisions (`{"a.b": ...}` against `{"a": {"b":
...}}`), empty key segments, and raw control characters in strings
are errors. Malformed JSON returns `Result.Err` with a position,
never a panic. Catalog input is budgeted: at most
`MAX_CATALOG_BYTES` (16 MiB) and `MAX_CATALOG_ENTRIES` (262144)
entries, nesting at most 128 levels, and claimed flattening paths
capped in count and summed length so skipped literals or long
nested keys cannot amplify path strings past the budgets — the
same budgets bound PO and MO input, and MO additionally caps the
summed original+translation
lengths at `MAX_MO_STRING_BYTES` before copying, so tables pointing
many entries at one shared string cannot amplify a small file into
gigabytes of decoded text.

Ways to load messages:

| Call | Effect |
|---|---|
| `t.add_json(locale, json)` | Parse and merge a JSON catalog; returns the entry count |
| `t.add_locales_json(json)` | Load a `{"en": {...}, "id": {...}}` bundle atomically; a locale named twice (even as `EN`/`en_US`/alias) is an error |
| `t.add_catalog(locale, entries)` | Merge a `Map<str, str>` of flat keys |
| `t.add_entry(locale, key, value)` | Set one message |
| `parse_catalog(json)` | Parse JSON into flat entries without a translator |
| `t.to_json(locale)` / `catalog_to_json(entries)` | Entries back out as pretty JSON |

Loading the same locale twice merges; later entries win. Locale tags
are normalized on the way in: `ID_id` and `id-id` both become `id-ID`
(`normalize_locale`, plus `language_of` and `region_of` helpers). Malformed tags normalize to `""` instead of being repaired: an empty subtag (`en--US`, `-en`, `en-`) or inner whitespace (`en - US`) is refused, never canonicalized into a tag the caller did not supply.
A multi-locale bundle loaded with `add_locales_json` is stricter: a
locale named twice — including spellings that only collide after
normalization, like `en` against `EN` or the legacy alias `in`
against `id` — is an error instead of a silent overwrite, and a
failed bundle loads nothing. Served translation text carries no
bidi embedding, override, or isolate controls (U+202A–U+202E,
U+2066–U+2069): they are stripped when a message enters the
translator, from substituted parameter values, from template and
branch literals, and from key/msgid fallback text, so a translation
or a name cannot reorder the surrounding UI. Directional marks
(U+200E, U+200F, U+061C) stay. `strip_bidi_controls` and
`contains_bidi_control` expose the same check.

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
`msgstr`, a plain `msgstr` on a plural entry (or `msgstr[n]` on a
singular one), a gap in the `msgstr[n]` indices, live and `#~`
obsolete lines mixed in one entry, and more plural forms than the
header declares are errors, as with msgfmt. Malformed input returns
`Result.Err` with a line number, never a panic. Header keys are
matched case-insensitively, and a repeated header field — exact or
differing only in case — is an error rather than a silent override.
PO text passed as a Blood `str` is UTF-8; `parse_po_bytes` /
`t.add_po_bytes` accept raw bytes and transcode the charset declared
in the header entry (UTF-8, US-ASCII, ISO-8859-1, or windows-1252;
a `charset=` mention in a comment or message does not count), and
MO catalogs are decoded with their declared charset the same way.
A header naming any other charset, declaring US-ASCII while
carrying high bytes, or declaring two charsets is rejected with an
error. `catalog.to_po()` writes a catalog back out as PO text
(comments, references, flags, previous records, and obsolete
entries included) that parses back to the same lookups; both
writers emit UTF-8 and rewrite the header charset to match, so a
Latin-1 catalog round-trips instead of mojibaking.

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
| `t.gettext_with(locale, msgid, params)` | Message with interpolation |
| `t.ngettext_with(locale, singular, plural, n, params)` | Plural form interpolated, `{count}` formatted for the serving locale |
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
Integer literals follow C: a leading `0` is octal (`010` is 8,
`08` is malformed). Nesting of parentheses, unary operators, and
ternary branches is capped, and a repeated `nplurals=`/`plural=`
key is an error. Division and remainder by zero yield 0, and the
result is clamped into `0..nplurals-1`. A catalog with no `Plural-Forms` header uses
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
default. A key found nowhere on the chain comes back as itself
(bidi controls stripped), so it stays visible in the UI instead of
rendering blank. At most 32 explicit fallbacks are examined and the
chain is capped at 128 entries, so a flooded or self-referential
fallback list cannot make every lookup quadratic.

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

A placeholder with no matching param stays as written, and a
substituted value is never rescanned. `\{` and `\}` produce literal
braces. The standalone form is `interpolate(text, params)`; build
params with `params()` and `insert`. `interpolate_html` additionally
HTML-escapes parameter values for text, quoted-attribute, and
unquoted-attribute contexts (space, tab, newline, CR, FF, `=`,
backtick, and `/` are entity-encoded too, and a value that is itself
a `javascript:`/`vbscript:`/`data:` URL becomes `#blocked`; the
template stays trusted markup) — plain `interpolate` does not escape
and is not HTML-safe. `placeholders(text)` lists up to 1024 referenced
names and `placeholders_match(source, translation)` checks a
translation references exactly the source's full set. This is simple
placeholder interpolation, not ICU MessageFormat. Templates that
arrive in ICU spelling use `format_message(locale, count, template,
params)`, which implements the `plural` (including `offset:N`, exact
`=N` against the original count, category and `#` on the adjusted
count), `selectordinal`, and `select` (value from params, unknown
value takes `other`) subsets, nested to depth 8 with `#` binding to
the nearest enclosing plural/selectordinal, and apostrophe quoting.
It returns `Result.Err` for other ICU argument types (`number`,
`date`, …), a missing `other` branch, duplicate/unknown selectors, a
`select` argument with no value, a malformed offset, a
plural/selectordinal locale outside the supported table (`fil` is
ordinal-only), or unbalanced braces instead of leaving them inert;
a select-only template needs no category rule and renders in any
locale. `format_selectordinal_message` keeps its narrower
selectordinal-only contract. Exact selectors match numerically
(`=01` is `=1`, and the pair together is a duplicate), non-ASCII
branch text renders whole, and aggregate rendered output is capped
at `MAX_CATALOG_BYTES` across literals, substitutions, and nested
branches.

## Plurals

Catalog keys carry a category suffix — `cart.items.one`,
`cart.items.other` — and `t.plural(locale, key, count, params)` walks
the fallback chain; at each step the category comes from the rules
of the locale whose catalog is being tried (the message locale, not
the requested one), trying `<key>.<category>`, `<key>.other`, and
finally the bare `<key>`. A less specific form in a preferred locale
therefore beats an exact category further down the chain. `{count}`
is filled automatically, formatted for the serving locale, unless
params already hold a `count`. `t.plural_decimal(locale, key, "1.5",
params)` does the same for fractional or representation-sensitive
counts given as decimal text.

Categories are `zero`, `one`, `two`, `few`, `many`, and `other`:

| Locale | Rule |
|---|---|
| `id`, `ms`, `ja`, `zh`, `ko`, `th`, `lo`, `km`, `my` | `other` for every count |
| `vi` | `one` below 1 and at exactly 1 (hand-adjusted following CLDR 49 as a reference; provenance, not a pin), else `other` |
| `en` | `one` for exactly 1, else `other` |
| `fr`, `pt` | `one` below 2, `many` for exact millions, else `other` |
| `pt-PT`, `es`, `it`, `ca` | `one` at exactly 1, `many` for exact millions, else `other` |
| `ru`, `uk`, `be`, `pl` | `one` / `few` / `many` by last digits |
| `hr`, `sr`, `bs` | `one` / `few` by last digits (fraction digits for decimals), else `other` |
| `cs`, `sk` | `one` / `few`; fractional counts are `many` |
| `ro` | `one` / `few` (fractional counts are `few`) / `other` |
| `lt` | `one` / `few` by last digits; fractional counts are `many` |
| `lv` | `zero` / `one` by last digits (fraction digits for decimals), else `other` |
| `ar` | `zero` / `one` / `two` / `few` / `many` / `other` |
| `ga`, `cy` | `one` / `two` / `few` / `many` (and `zero` for `cy`) |

Indonesian therefore needs only the `other` form, while English needs
`one` and `other`. These are hand-coded rules modelled on CLDR
cardinal categories for the languages in the table (unpinned, not
generated from or pinned to a CLDR release or data file), fractional
counts included, and the test suite carries characterization vectors
for each one. The `vi` rule was hand-adjusted following CLDR 49 as a
reference (provenance, not a pin; unpinned); the rest was
spot-checked against ICU (version not recorded, unpinned), so no ICU
version is claimed either. `cldr_rules_version()` returns
`"unpinned-hand-coded-plural-ordinal-grouping-currency-clock-vi-ref-cldr49"`
so callers can detect this unpinned state, and
`cldr_rules_version_checked(requested)` accepts only that exact
string and returns an explicit error for any other requested
version, including a bare CLDR release number (unpinned here, so
never accepted).
`plural_category(locale, count)` reads its integer count exactly,
with no float in between, so counts past 2^53 keep their true last
digits. Categories can depend on the visible representation, not
only the value — English `1.0` is `other`, Latvian `0.11` is `zero`
but `0.110` is `other` — so `plural_category_decimal(locale, "1.0")`
reads decimal text exactly and returns `Result`; the float form
`plural_category_f(locale, value)` sees only the value and its
shortest spelling, so it cannot tell `1` from `1.0`.
`plural_categories(locale)` lists the categories a rule can produce.
Negative counts read by absolute value. The table above is the whole
supported set: `plural_supported_locales()` lists its 32 rule keys
(31 languages plus region-sensitive `pt-PT`, detected through script
subtags too, so `pt-Latn-PT` is `pt-PT` while `pt-BR` stays `pt`)
and `plural_supported(locale)` tests a tag against it. A locale
outside the table — `de`, `hi`, an alias landing outside it such as
`iw`→`he`, a private-use tag, or an invalid tag — has no rule here:
the plain entry points fall back to `other` / `["other"]` instead of
guessing a one/other rule, `plural_category_decimal` returns
`Result.Err`, and the checked entry points
(`plural_category_checked`, `plural_category_f_checked`,
`plural_category_decimal_checked`, `plural_categories_checked`,
`ordinal_category_checked`, `ordinal_categories_checked`) return an
explicit error naming the normalized locale, or `invalid plural
locale` for a tag that does not normalize. A `Translator` catalog in
an unsupported language likewise serves its `.other` form, while a
supported catalog serving an unsupported request keeps the serving
locale's rule.

Ordinals ("1st", "2nd", "3rd") come from hand-coded rules modelled
on CLDR ordinal categories (unpinned, not pinned to a CLDR release)
for the same languages: `ordinal_category(locale, count)`,
`ordinal_categories(locale)`, and `t.ordinal(locale, key, count,
params)` over `<key>.<category>` catalog suffixes, exactly like
`t.plural`. English splits one/two/few/other by last digits, `fr`
takes `one` at exactly 1, `uk` takes `few` at 3, 23, … (not 13),
and `ar`/`ru`/`id` are `other` for every count. An unsupported
locale is `other` in the plain calls and an error in
`ordinal_category_checked` / `ordinal_categories_checked`, as above.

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
The Indian numbering system groups the last three digits, then
pairs — `en-IN` and `hi` render 12345678 as `1,23,45,678` and
100000 as `1,00,000` — for the languages in this hand-coded list
modelled on CLDR grouping data (unpinned, not generated from a CLDR
data file) that carry the pattern (`hi`, `bn`, `ta`, `te`, `mr`,
`gu`, `ml`, `pa`, `or`, `as`, `ne`, `kok`, `sa`, in any region) and
for English in India only; `kn-IN` and `ur-IN` keep three-digit
grouping in this unpinned hand-coded table. Digits themselves stay
Latin.
Formatting runs on decimal digits, never binary float arithmetic, so
a float formats as the decimal it spells: `2.675` at two places is
`2.68`, not `2.67`. NaN and infinities spell out as `NaN`, `inf`, and
`-inf`. `format_number_decimal(locale, amount, decimals)` takes the
amount as decimal text instead and keeps every digit within the
declared caps — at most 10,000 input characters, an exponent of
at most 10,000, and at most 100 places — returning
`Result<str, str>` for malformed input or input past a cap,
never a silent truncation. (So `1e10000` renders its full
10,001 digits, grouped; `1e10001` is an error.) The legacy
float forms (`format_number`, `format_percent`,
`format_currency_decimals`) clamp `decimals` above 10 to 10 —
declared compatibility behavior; `format_number_checked`,
`format_percent_checked`, and `format_currency_decimals_checked`
error instead, and also error on non-finite values.

Currency formatting uses each currency's exponent — the number of
fraction digits it is formatted with. IDR, JPY, KRW, VND, HUF, and
the other zero-decimal currencies use 0; BHD, JOD, KWD, LYD, OMR, and
TND use 3; USD, EUR, and the other codes in the hand-coded
known-code table use 2. Ask directly with
`currency_exponent(code)` — the legacy form, which reads every
code outside the zero/three lists as 2, known or not (`XYZ`,
`JP`, and `""` included; declared compatibility behavior).
`currency_exponent_checked(code)` is the fail-closed form: it
errors on a malformed code and on a well-shaped code the table
does not know, without echoing the caller's code, so a typo
such as `JP` for JPY cannot silently rescale an amount by 100.
`format_currency_checked` and `format_currency_decimal_exact`
build on it and likewise refuse unknown codes; the legacy
`format_currency` still renders `XYZ` at scale 2 and an invalid
code as `???` at scale 2, as declared here. These are display fraction digits
modelled on CLDR currency data (unpinned hand-coded table, not
generated from or pinned to a CLDR release; see
`cldr_rules_version()`), and they are not ISO 4217 minor-unit
exponents: IDR is 0 here against ISO 4217 exponent 2, IQD and COP
are 0 against ISO 4217 exponents 3 and 2, and HUF is 0 against ISO
4217 exponent 2. Symbols are built in for IDR (`Rp`), USD
(`$`), EUR (`€`), GBP (`£`), JPY (`¥`), KRW (`₩`), SGD (`S$`), AUD
(`A$`), MYR (`RM`), THB (`฿`), CNY (`¥`), INR (`₹`), VND (`₫`), PHP
(`₱`), HKD (`HK$`), NZD (`NZ$`), and BRL (`R$`); a code without a
built-in symbol renders as `CODE amount`, so KWD renders
`KWD 1.234`. The amount itself always follows the locale's
separators, negatives put the sign first (`-$1,234.50`), and
`format_currency_decimals` overrides the decimals.

Money that must never pass through a float has exact entry points:

```blood
format_currency_decimal("en-US", "2.675", "USD")   // .Ok("$2.68")
format_currency_decimal("en-US", "1.2345", "KWD")  // .Ok("KWD 1.235")
format_money_minor("en-US", 2675, "USD")           // $26.75
format_money_minor("en-US", 5, "KWD")              // KWD 0.005
parse_money_minor("26.75", "USD")                  // .Ok(2675)
parse_money_minor("1.005", "USD")                  // .Err: excess precision
```

`format_currency_decimal` is display-only: it always rounds
half away from zero at the currency exponent (the only rounding
mode — there is no half-even or truncate mode), so `"1.005"`
USD displays as `$1.01` and a rounded display string must
never be read back as a ledger record. `parse_money_minor` is
the ledger direction and rejects that same amount;
`format_currency_decimal_exact` is its display twin, erroring
on excess precision (trailing zeros such as `"1.500"` USD are
exact and pass). `format_money_minor` renders integer minor
units with no rounding at all, across the full `i64` range;
`parse_money_minor` converts decimal text back to minor units
and rejects amounts with more precision than the exponent
holds, and amounts outside the `i64` minor-unit range, instead
of rounding them silently. The accepted amount grammar is
`[+-] (digits ["." [digits]] | "." digits) [eE [+-] digits]`
with edge whitespace trimmed — so `+26.75`, `.75`, `26.`, and
`1.2e1` parse, while grouping commas (`1,234.00`) do not. "Minor"
in both names means units of the display exponent above (modelled
on CLDR currency data, unpinned), not ISO 4217 minor units:
`parse_money_minor("1.00", "IDR")` is `.Ok(1)`, not 100, and
`format_money_minor("en-US", 100, "IDR")` renders `Rp100`.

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
7 = Sunday); other locales use the English names with day-first order
in the unchecked calls. Date order and clock follow the language
and region subtags, so `en-US-u-nu-latn` and `en-US-POSIX` are still
US English; bare `en` and `en-CA` dates use ISO order
(`2026-01-05`), `en-CA`/`en-AU`/`en-NZ`/`en-IN`/`en-PH` keep a
12-hour clock, and `en-GB` is day-first on a 24-hour clock. The
checked variants (`format_date_checked`, `format_date_long_checked`,
`format_time_checked`) return `Result.Err` for a locale whose names
they do not have instead of serving English names under a foreign
tag; `supported_date_locales()` lists representative supported
tags.

Unix seconds, read as UTC:

```blood
format_unix_date("id-ID", 0)      // 1 Januari 1970
format_unix_datetime("en-US", 0)  // Thursday, January 1, 1970 12:00:00 AM
format_unix_datetime("id-ID", 0)  // Kamis, 1 Januari 1970 00.00.00
```

### Time zones

Named-zone conversion is **experimental and not pinned to a tzdata
release**: 20 hand-coded zones (frozen list; adding one requires a
per-zone audit plus transition vectors from a pinned tzdata
artifact) with the daylight-saving rules currently in force,
extrapolated unchanged from 2008-01-01 UTC through 9999-12-31 UTC.
That extrapolation is not knowledge of future law.
`time_zone_rules_version()` returns
`"unpinned-hand-coded-20-zones-extrapolated-2008-9999"` so callers
can detect the unpinned state instead of assuming a tzdata pin.
Supported zones: `UTC`, `Asia/Jakarta` (WIB),
`Asia/Makassar` (WITA), `Asia/Jayapura` (WIT), `Asia/Bangkok`,
`Asia/Singapore`, `Asia/Shanghai`, `Asia/Tokyo`, `Asia/Kolkata`
(UTC+5:30), `Asia/Dubai`, `Europe/London` (GMT/BST), `Europe/Paris`
and `Europe/Berlin` (CET/CEST), `America/New_York` and
`America/Toronto` (EST/EDT), `America/Chicago` (CST/CDT),
`America/Denver` (MST/MDT), `America/Los_Angeles` (PST/PDT),
`Australia/Sydney` (AEST/AEDT), and `Pacific/Auckland` (NZST/NZDT).
`supported_time_zones()` lists them.

```blood
utc_offset_seconds("America/New_York", 1721044800)       // .Ok(-14400), EDT
time_zone_abbreviation("Asia/Jakarta", 1721044800)       // .Ok("WIB")
format_unix_datetime_zone("id-ID", 1721044800, "Asia/Jakarta")
// .Ok("Senin, 15 Juli 2024 19.00.00 WIB (UTC+07:00)")
zoned_datetime("Europe/London", 1721044800)              // wall-clock fields
unix_from_zoned("Asia/Jakarta", 2024, 7, 15, 19, 0, 0)   // .Ok(1721044800)
```

`zoned_datetime(zone, seconds)` returns the wall-clock fields plus
`offset_seconds`, `abbreviation`, and `is_dst`;
`format_unix_date_zone` and `format_unix_datetime_zone` render them
in a locale. `unix_from_zoned(zone, year, month, day, hour, minute,
second)` converts wall-clock time back. Formatted zone output
always carries the numeric offset (`WIB (UTC+07:00)`), because
abbreviations alone are ambiguous (CST, BST, IST); plain
`format_unix_datetime_utc` labels its output `UTC`. The checked
date/time formatters (`format_date_checked`,
`format_date_long_checked`, `format_time_checked`) reject invalid
fields; the unchecked legacy formatters remain for compatibility
and do not validate. Rules are extrapolated from 2008-01-01 UTC
through 9999-12-31 UTC; before 2008 is an explicit error, not a
historical-rules guess. Outside that span, an unknown zone name
(aliases such as `Etc/UTC` included), an invalid
date, a wall time in the spring-forward gap, and a wall time in the
fall-back overlap are all explicit `Result.Err` values — never a
silent shift. `unix_from_zoned_fold(..., second_occurrence)` resolves
an overlap by choosing its first (daylight-time) or second
(standard-time) occurrence; a gap stays an error in both.

**Breaking format change (declared):** `format_unix_datetime_zone`
always appends the numeric UTC offset — `… WIB` became
`… WIB (UTC+07:00)` — because abbreviations alone are ambiguous
(CST/BST/IST). The suffix grammar is ` (UTC+HH:MM)` or
` (UTC-HH:MM)`: one space, explicit sign, two-digit zero-padded
hour and minute, following the instant (Chicago renders
`CST (UTC-06:00)` in winter and `CDT (UTC-05:00)` in summer).
Consumers matching, snapshotting, or parsing the exact string
must update. Migration: do not parse display strings — store
unix seconds plus the zone id and format only when displaying.
If parsing is unavoidable, dual-read during transition (accept
the old bare abbreviation and the new suffix, e.g. strip
` \(UTC[+-]\d{2}:\d{2}\)$` before a legacy parser) and compare
instants, not stored strings; old stored strings need no mass
rewrite. There is no legacy-format toggle or abbreviation-only
variant. Snapshot diffs from this change should touch only the
offset suffix; a diff that also moves the clock is a bug, not
migration. `format_unix_datetime_utc` is unchanged.

## Locale negotiation

Pick the best loaded locale for a wish list or an `Accept-Language`
header value. An exact tag wins, then the closest related tag (a
bare-language catalog beats a sibling region, and `zh-Hant` prefers
a Traditional catalog over a Simplified one), then the default.
`q` weights are honored, with the RFC 7231 qvalue grammar (`0`,
`0.`, `0.125`, `1`, `1.`, `1.000`); a valid tag with a malformed
`q` — including a bare `;q` with no value — is rejected as if
`q=0`, never skipped and never read as weight 1, so a readable
refusal cannot be dropped and then served as the default. That is
fail-closed: a malformed positive weight (`q=2`, `q=1.001`) also
rejects its tag. Only an invalid tag is skipped, since it names no
candidate that could be rejected. The
header is scanned piece by piece with caps on examined bytes
(64 KiB), pieces, and parameters per piece — a piece past the
parameter cap is malformed, rejects its tag, and is not walked
through its remaining segments —
so an oversized header is never materialized whole. When the
header is truncated at 64 KiB, only pieces terminated by a comma
inside the examined region are parsed; the partial tail piece is
dropped whole, so a refusal cut mid-tag can never be misread as
a positive wish for a different tag. The wish-list form examines
at most 256 wishes, and both forms examine at most the first 256
`available` entries (duplicates after normalization collapse to
one); entries past that cap are ignored, never selected. Error messages never echo caller
or catalog text, so an invalid locale, currency code, amount, or
msgid cannot inject newlines or other content into logs.

A `q=0` range is an explicit rejection, and within the examined
caps above a locale it covers is never selected — not through a
broader positive range, not through `*`, and not as the default.
A refusal past the caps (after 64 KiB, or in a piece past the
256th) is not examined and so cannot be honored; that anti-DoS
bound is declared here rather than hidden behind "never". Ranges
compare after normalization: the legacy alias `sh` is the range
`sr-Latn`, so `sh;q=0` rejects a `sr-Latn` catalog but not a bare
`sr` one, while `sr;q=0` rejects both; an extension range covers
only itself (`en-u-ca-buddhist;q=0` rejects neither `en` nor
`en-US`); a grandfathered tag covers itself (`i-klingon;q=0`
rejects an `i-klingon` catalog). The default serves only when it
is itself in `available` (and not rejected); otherwise the first
available locale that is not rejected serves, and `""` when
there is none — the wildcard and no-match paths agree, in both
`negotiate` and `negotiate_accept_language`. The most specific covering range
decides, so `en-US;q=0, en;q=0.8` rejects `en-US` yet accepts
`en-GB`, while `id;q=0, id-ID;q=0.9` accepts `id-ID` and rejects
every other `id` tag. When the default itself is rejected, the
first available locale that is not rejected serves instead; when
every candidate is rejected the result is `""`, so the caller can
answer accordingly rather than serve a refused language.

```blood
let available = Vec.new<str>()
available.push("en-US")
available.push("id-ID")
negotiate_accept_language("id;q=0.9, en;q=0.5", available, "en-US")  // id-ID
```

`negotiate(requested, available, default)` takes the wish list
directly as `Vec<str>`.

## Example

`cd examples && blood run` executes `examples/main.blood`, which loads
English and Indonesian catalogs and prints:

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
- Plural and ordinal categories cover the languages in the table
  above; other languages fall back to cardinal and ordinal `other`
  in the legacy entry points and are an explicit error in the
  `*_checked` entry points (`fil` carries an ordinal rule only). Date and time names are English and
  Indonesian only, digits stay Latin in every locale (no
  Devanagari/Bengali/Arabic-Indic digit shaping), and currency
  symbols cover the codes listed above (other codes render as
  `CODE amount` with their exponent applied).
- Time-zone rules are experimental, hand-coded for the frozen
  20 zones above, and **not pinned to any tzdata release**
  (`time_zone_rules_version()` says so); rules currently in force
  are extrapolated 2008-01-01 UTC through 9999-12-31 UTC, which
  future legislation can invalidate. Earlier instants are an
  explicit error rather than a guess at historical rules, and
  zones beyond the list (aliases included) are not resolved.
- `ParseLimits` is lower-only: defaults equal the hard catalog
  caps (16 MiB input/decoded/string, 262144 entries, depth 128),
  callers may only tighten them, and the plain `parse_*` entry
  points run with the defaults. The `*_with_limits` entry points
  (`parse_catalog_with_limits`, `parse_po_with_limits`,
  `parse_po_bytes_with_limits`, `parse_mo_with_limits`,
  `Translator.add_json_with_limits`) enforce every field inside
  the parsers: input bytes before parsing, entries as they
  arrive, per-string bytes (PO fields after continuation
  joining; MO raw strings before copying), aggregate decoded
  string bytes (a shared-string MO cannot amplify past it), and
  JSON nesting depth. PO/MO are flat, so depth has nothing to
  bound there; PO comments/references and `parse_po_bytes`
  transcoding are bounded by the input limit, not counted as
  decoded strings.
- `catalog.to_mo()` writes no hash table (readers do not need one)
  and `catalog.to_po()` writes one-line strings without wrapping.
- Locale negotiation ranks related tags by closeness, script
  subtags included, with likely-script hints for the common traps
  (`zh-TW` prefers `zh-Hant`, `zh-CN` prefers `zh-Hans`, `es-419`
  prefers a Latin-American catalog over `es-ES`), but it is not a
  full likely-subtags database: a bare `zh` wish takes the first
  available `zh` catalog in list order. It is a closeness ranking,
  not RFC 4647 lookup.
- Interpolation is simple `{name}` substitution (plus the `{{ name }}`
  and `%{name}` spellings); ICU MessageFormat support is the
  `plural`/`selectordinal`/`select` subset in `format_message`
  (integer counts only, no decimal plural operands in message
  syntax) plus the narrower `format_selectordinal_message` — no
  `number`/`date` argument types, collation, or transliteration.
- Plural, ordinal, Indian-grouping, currency-exponent, and
  English 12-hour-clock tables are hand-maintained (unpinned) with
  characterization test vectors, not generated from or pinned to a
  CLDR release or data file; `cldr_rules_version()` returns
  `"unpinned-hand-coded-plural-ordinal-grouping-currency-clock-vi-ref-cldr49"`.
  The `vi` rule was hand-adjusted following CLDR 49 as a reference
  (provenance, not a pin; unpinned), and the rest was spot-checked
  against ICU (version not recorded, unpinned). Currency exponents
  are display fraction digits modelled on CLDR currency data
  (unpinned), not ISO 4217 minor-unit exponents.

## Development

```bash
blood check
blood test --release    # 148 tests, including deterministic PO/MO/plural
              # parser fuzz and catalog/expression budget caps
              # (fuzz_tests.blood)
cd examples && blood run     # example program
```

Requires Blood 0.0.28+. Blood is pre-alpha; APIs may change with the
language.

## License

MIT. See `LICENSE`.
