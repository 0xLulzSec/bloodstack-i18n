# Changelog

All notable changes to this package are documented in this file.
The format follows Keep a Changelog, and versions follow semantic versioning.

## [Unreleased]

- ICU MessageFormat completed past selectordinal: new
  `format_message(locale, count, template, params)` implements
  `plural` (including `offset:N`, exact `=N` against the original
  count, category and `#` on the adjusted count), `selectordinal`,
  and `select` (value from params, unknown value takes `other`),
  nested to depth 8 with `#` binding to the nearest enclosing
  plural/selectordinal. Fail-closed: `number`/`date`/other ICU
  types, missing `other`, duplicate/unknown selectors, exact
  selectors in `select`, a `select` argument with no value,
  malformed or over-cap offset, offset underflowing i64, and a
  plural/selectordinal locale outside the hand-coded category
  table (unpinned; `fil` is ordinal-only) are explicit errors,
  never a guessed category. `format_selectordinal_message` keeps
  its narrower contract unchanged.
- Audit hardening integrated with the checked-API surface:
  MessageFormat aggregate output is capped at `MAX_CATALOG_BYTES`
  across literals, substitutions, and nested branches, and simple
  placeholders no longer rescan the whole template. PO parsing
  rejects comments/flags inside an entry, `#|` records inside an
  entry, non-canonical `msgstr[ 1]` / `msgstr[01]` indices, raw
  control bytes in strings, and `\x` escapes past two hex digits;
  tab-separated references split correctly. Catalog scale: header
  duplicate detection is linear with a 512-field cap, lookups use
  a built index, a gettext merge past the entry/decoded-byte
  budgets is refused whole, MO strings may not overlap the hash
  table, hash entries are validated, and a nonzero MO revision
  minor is rejected. `normalize_locale` rejects empty subtags and
  inner whitespace (`en--US`, `-en`, `en - US`); negotiation keeps
  the 256-entry examined cap and the fail-closed default rule,
  with map de-duplication and one-pass rejection filtering;
  `placeholders` lists at most 1024 names while
  `placeholders_match` compares full sets. Breaking:
  `interpolate_html` now also entity-encodes space, tab, newline,
  CR, FF, `=`, backtick, and `/` in values and replaces
  `javascript:`/`vbscript:`/`data:` values with `#blocked`, so
  unquoted-attribute and URL contexts cannot be broken out of.
  `fil` ordinal category/categories now apply (ordinal-only;
  cardinal checked entry points still refuse it). Test fixtures
  resolve from both the package root and `examples/`. CI is pinned
  (checkout SHA, ubuntu-24.04) and runs the test suite from
  `examples/` plus `ci-smoke.sh`. Test count 148 -> 156.

## [0.3.2] - 2027-01-01

### Changed

- Workspace toolchain pin moved from Blood 0.0.28 to Blood 0.0.29; package patch version bumped for the 0.0.29 retest. SHA256SUMS regenerated (workflow file excluded; it is landed separately).

## [0.3.1] - 2027-01-01

### Added

- NOTICE file with copyright and license attribution, added after the v0.3.0 tag; patch release so the tagged tree carries it.


## [0.3.0] - 2027-01-01

- **BREAKING:** `format_unix_datetime_zone` now always appends
  the numeric UTC offset to its output, e.g. `… WIB` became
  `… WIB (UTC+07:00)` (suffix grammar ` (UTC+HH:MM)` /
  ` (UTC-HH:MM)`, following the instant across DST). Zone
  abbreviations alone are ambiguous (CST/BST/IST), so the
  offset is part of the format. Consumers matching,
  snapshotting, or parsing the exact string must update; see
  the migration note in the README time-zone section (store
  unix seconds + zone id, dual-read stored strings, no
  legacy-format toggle exists). `format_unix_datetime_utc`
  is unchanged. This entry must move into the version section
  of the first release that contains it before any tag is
  made; the package version is not bumped by this declaration.
- **BREAKING:** locale negotiation is fail-closed at its edges.
  A header truncated at the 64 KiB examined cap now parses only
  comma-terminated pieces; the partial tail piece is dropped
  whole, so a refusal cut mid-tag (`en-US;q=0` cut after
  `en-U`) is never misread as a positive wish. The default
  locale serves only when it is itself in `available` (and not
  rejected); otherwise the first available locale that is not
  rejected serves, and `""` when there is none, consistently
  for `negotiate`, `negotiate_accept_language`, the wildcard,
  and the no-match path. Both forms examine at most the first
  256 `available` entries. Declared scope: `sh;q=0` is the
  range `sr-Latn` (rejects `sr-Latn`, not bare `sr`),
  extension ranges cover only themselves, grandfathered tags
  cover themselves, and a refusal past the examined caps is
  not honored (anti-DoS bound, now stated in the README).
- Added: `currency_exponent_checked(code)` — `Err` for a
  malformed code and for a well-shaped code outside the
  hand-coded known-code table, without echoing the caller's
  code — plus `format_currency_checked`,
  `format_currency_decimals_checked`, `format_percent_checked`
  (decimals past 10 and non-finite values are `Err` instead of
  the legacy clamp/label), and
  `format_currency_decimal_exact` (excess precision is `Err`,
  trailing zeros pass). The legacy forms keep their declared
  behavior: `currency_exponent` reads unknown/malformed codes
  as 2, `format_currency` renders `XYZ` at scale 2 and an
  invalid code as `???`, float forms clamp decimals to 10,
  and `format_currency_decimal` remains display-only, always
  rounding half away from zero (the only rounding mode).
  Declared caps and grammar: decimal text at most 10,000
  characters, exponent at most 10,000, at most 100 places;
  money grammar `[+-] (digits ["." [digits]] | "." digits)
  [eE [+-] digits]`, grouping commas rejected.
- Added (recorded late, shipped earlier in this unreleased
  line): `ParseLimits`, `default_parse_limits`,
  `time_zone_rules_version`, and the five `*_with_limits`
  entry points (`parse_catalog_with_limits`,
  `parse_po_with_limits`, `parse_po_bytes_with_limits`,
  `parse_mo_with_limits`, `Translator.add_json_with_limits`).

- Breaking: plural/ordinal locales outside the supported table
  no longer inherit a guessed generic one/other rule.
  `plural_supported_locales()` / `plural_supported(locale)` name
  the 32 rule keys (31 languages plus `pt-PT`, now detected
  through script subtags, so `pt-Latn-PT` takes the `pt-PT`
  rule); the plain entry points fall back to `other` /
  `["other"]` for an unsupported or invalid locale,
  `plural_category_decimal` returns `Err`, and new checked entry
  points (`plural_category_checked`, `plural_category_f_checked`,
  `plural_category_decimal_checked`, `plural_categories_checked`,
  `ordinal_category_checked`, `ordinal_categories_checked`)
  return an explicit error. Languages that happened to match the
  old generic rule (`de`, `nl`, `sv`, …) now read `other` at
  count 1 until they enter the table with characterization
  vectors. A `Translator` catalog in an unsupported language
  serves its `.other` form; a supported catalog serving an
  unsupported request is unchanged.
- CLDR label downgraded to match provenance (unpinned): plural,
  ordinal, Indian-grouping, currency-exponent, and English
  12-hour-clock tables are now stated everywhere as hand-coded
  rules modelled on CLDR data (unpinned, not generated from or
  pinned to a CLDR release), the `vi` rule as hand-adjusted
  following CLDR 49 as a reference (provenance, not a pin), and
  the ICU spot-check as version not recorded (unpinned).
  `cldr_rules_version()` returns
  `"unpinned-hand-coded-plural-ordinal-grouping-currency-clock-vi-ref-cldr49"`,
  and `cldr_rules_version_checked(requested)` accepts only that
  exact string, returning an explicit error for any other
  requested version. Currency exponents are declared display
  fraction digits modelled on CLDR currency data (unpinned),
  not ISO 4217 minor-unit exponents (IDR/IQD/COP/HUF differ).
  No plural, ordinal, grouping, or exponent behaviour changed.
  A fail-closed label gate (`cldr-label-gate.py`, wired into CI
  and `ci-smoke.sh`) rejects unqualified CLDR claims (unpinned
  qualification required in the same sentence) on the public
  surfaces.
- Accept-Language negotiation is fail-closed on a malformed weight:
  a valid tag whose `q` is malformed (`q=0.0000`, `q=00`, `q=-0`,
  `q=`, bare `;q`) or whose piece overflows the 16-parameter cap is
  now rejected as if `q=0` instead of being skipped, so a readable
  refusal is no longer dropped and then served through the default.
  A malformed positive weight (`q=2`, `q=1.001`) likewise rejects
  its tag; only an invalid tag is still skipped.
- Audit fix: PO `#|` previous-entry lines can no longer corrupt
  the active entry — a `#|` continuation only extends a previous
  field, a plain continuation after `#|` is an error, duplicate
  previous records are rejected, and `#~|` after a complete
  obsolete entry attaches to the next entry.

- Differential review round 4 (security): `format_selectordinal_message`
  no longer traps on non-ASCII literal text (branch, quoted, or
  outer) and strips bidi controls from the whole rendered message;
  exact selectors canonicalize (`=01` matches 1, `=-0` matches 0,
  `=1` with `=01` is a duplicate). Bidi stripping now also covers
  `interpolate` template literals and key/msgid/plural fallback
  text. Error messages no longer echo caller or catalog text
  (invalid locale/currency/amount/zone, duplicate keys and
  entries, Plural-Forms and message-format errors), closing
  log/header injection through crafted inputs. Accept-Language
  examination is capped at 64 KiB and a parameter-flooded piece is
  rejected without scanning its remaining segments; wish lists
  examine at most 256 entries, fallback lists at most 32, and the
  fallback chain at most 128 entries. Generated PO comment, flag,
  reference, and header lines have control bytes and bidi controls
  neutralized so a crafted catalog cannot inject directives into
  `to_po` output. Breaking: error message text changes (the echoed
  input is gone), served fallback/template text loses bidi
  controls, and inputs past the new examination caps are ignored.
- Differential review round 3: bidi embedding/override/isolate
  controls (U+202A–U+202E, U+2066–U+2069) are stripped from
  translations entering the translator, from gettext text as it is
  served, and from substituted parameter values
  (`strip_bidi_controls`/`contains_bidi_control` added; directional
  marks stay, parsed gettext entries keep their original forms);
  `add_locales_json` loads a multi-locale bundle atomically and
  rejects a locale named twice after normalization (`en`/`EN`,
  `en-US`/`en_US`, `in`/`id`); Accept-Language qvalues follow the
  RFC 7231 grammar (`q=0.` rejects, `q=1.` is full weight), a bare
  `;q` is malformed instead of weight 1, grandfathered ranges
  (`i-klingon`) parse, and the header is scanned with piece and
  parameter caps instead of split whole; date order and clock
  follow language/region subtags (`en-US-u-nu-latn` stays US,
  `en-CA` is ISO order on a 12-hour clock) and the checked date
  formatters error on locales whose names they lack; Indian
  grouping (`1,23,45,678`) applies to `en-IN` and the languages
  in the hand-coded list modelled on CLDR grouping data
  (unpinned) carrying the pattern, with `kn-IN`/`ur-IN` staying
  three-digit; ordinal categories modelled on CLDR (unpinned
  hand-coded table; `ordinal_category`,
  `ordinal_categories`, `Translator.ordinal`) and the ICU
  `selectordinal` message subset (`format_selectordinal_message`,
  exact `=N` selectors, `#`, nesting, apostrophe quoting, explicit
  errors for other ICU types) are supported; plural fixes from an
  ICU differential: lv trailing `.0` keeps its integer category
  (`"1.0"` one, `"11.0"` zero) and ca `"1.0"` is `other`.
  Breaking: served text loses bidi controls it previously kept,
  checked date/time formatters now error for non-en/id locales,
  `en-CA`/`en-AU`/`en-NZ`/`en-IN`/`en-PH` times and Indian-grouping
  locales render differently, and `supported_date_locales` lists
  `en-GB`/`en-CA` as well.
- Differential review round 2: `placeholders` scans exactly like
  `interpolate`, so a nested placeholder inside an invalid brace
  group (`{x {secret}}`) is reported instead of letting
  `placeholders_match` approve a translation that substitutes a
  parameter the source never had; `normalize_locale` rejects
  non-BCP-47 tags (`../../etc`, control characters, digit
  languages, overlong subtags) to `""`, catalogs for invalid
  locales load nothing, and `set_default` keeps the previous
  default; the str-returning currency formatters render an
  invalid code as `???` instead of echoing caller text;
  reloading a catalog where a message is now only obsolete evicts
  the stale translation (a live entry in the same catalog still
  wins), `has_key` ignores obsolete-only entries, and fuzzy flag
  case variants stay fuzzy; MO rejects a multi-form header entry,
  a declared hash table pointing outside the file, and empty
  strings pointing into the header or tables.
- Differential parser hardening: JSON empty key segments
  (`.a`, `a.`, `a..b`) are errors and claimed flattening paths are
  capped in count and summed length; plural expressions read C
  octal literals, cap nesting depth, and reject repeated
  `nplurals=`/`plural=` keys; PO rejects plain/indexed `msgstr`
  spelling mismatches, `msgstr[n]` gaps, live/obsolete line mixing,
  and duplicate header fields (case variants included), with the
  entry budget enforced as entries arrive; `parse_po_bytes` takes
  the charset only from the header entry, `charset = "..."` spacing
  and quoting are recognized, duplicate charset parameters and
  US-ASCII catalogs carrying high bytes are rejected, and
  `to_mo`/`to_po` rewrite the header charset to the UTF-8 they
  emit so Latin-1 catalogs round-trip.
- Plural fixes in the hand-coded table modelled on CLDR
  categories (unpinned): hr/sr/bs and lv fractional counts
  read the f/v operands (CLDR terminology, unpinned; sr 1.1 is
  `one`, lv 1.11 is `zero`), pt-PT has its own rule instead of
  folding into pt, vi was hand-adjusted following CLDR 49 as a
  reference (provenance, not a pin; `one` below 1 and at 1),
  es/it/ca gain exact-million
  `many`, and `plural_category_decimal` reads representation-exact
  decimal text (en "1.0" is `other`, lv "0.110" is `other`).
  `Translator.plural` now picks the category and `{count}` format
  from the serving catalog's locale, `plural_decimal` selects
  fractional messages, and `plural_categories` lists a rule's forms.
- MO amplification cap: summed original+translation lengths are
  budgeted (`MAX_MO_STRING_BYTES`) before any copy, entry counts
  are capped (`MAX_CATALOG_ENTRIES`), originals must be strictly
  ascending, tables/strings must not overlap the header or tables,
  and excess NUL-separated forms are rejected before splitting.
- Parser hardening: JSON catalogs get byte/entry/nesting budgets,
  strict literal grammar, duplicate/collision/empty-segment errors,
  BOM acceptance, and orphan-surrogate handling; `catalog_to_json`
  escapes every control character. PO rejects unknown escapes,
  out-of-range octal, a second or late header, and msgid_plural
  after msgstr; NUL/EOT bytes in msgid/context/forms are rejected.
  Plural-Forms arithmetic saturates instead of trapping on overflow.
- Interpolation is linear on unmatched braces with bounded names
  and capped expansion; `interpolate_html`, `placeholders`, and
  `placeholders_match` added. `gettext_with`/`ngettext_with`
  interpolate with `{count}` formatted for the serving locale.
- Merge consistency: reloading a gettext catalog with a message
  fuzzy/untranslated removes its stale plain copy, so `translate`
  and `gettext` agree; gettext-only locales are visible to
  `locales`/`has_key`/`has_exact`/`to_json`. Duplicate-check,
  catalog merge, and `to_mo` sorting are no longer quadratic.
- Negotiation: legacy aliases canonicalize (in/iw/mo/tl/sh),
  extension subtags stay lowercase, likely-script hints prefer
  zh-Hant for zh-TW and a Latin-American catalog for es-419,
  wildcard wishes resolve, header entries are capped, and
  `negotiate_accept_language_opt` returns `Option`.
- Checked formatting: `format_date_checked`,
  `format_date_long_checked`, `format_time_checked`,
  `format_number_checked`, `format_unix_datetime_utc`,
  `supported_date_locales`, zero-decimal currency list completed
  in the hand-coded table modelled on CLDR currency data
  (unpinned), ISO years zero-padded, `remove_entry` added.

- Accept-Language negotiation treats `q=0` as an explicit rejection:
  a covered locale is never selected through a broader range, `*`,
  or the default; the most specific covering range decides, a
  rejected default yields the first non-rejected available locale,
  and full rejection returns `""`. Malformed qvalues are skipped
  instead of reading as weight 1, and related tags rank by
  closeness, script subtags included.
- Plural categories come from hand-coded rules modelled on CLDR
  cardinal categories (unpinned) for every supported language
  in the table, with characterization test vectors per language: `fr`/`pt`
  exact millions are `many`, `hr`/`sr`/`bs` end in `other`,
  fractional counts are `many` in `cs`/`sk`/`lt` and `few` in
  `ro`, and integer counts stay exact past 2^53.
- Money formatting is decimal-exact: formatting runs on decimal
  digits (2.675 USD renders `$2.68`), currency exponents cover
  zero-decimal and three-decimal currencies via
  `currency_exponent`, and `format_currency_decimal`,
  `format_money_minor`, `parse_money_minor`, and
  `format_number_decimal` keep amounts exact end to end, with
  excess precision and overflow as explicit errors.
- Time-zone conversion for 20 named zones with current
  daylight-saving rules (`zoned_datetime`, `utc_offset_seconds`,
  `time_zone_abbreviation`, `format_unix_datetime_zone`,
  `unix_from_zoned`, `unix_from_zoned_fold`), applied from
  2008-01-01 UTC through 9999; unknown zones, out-of-range
  instants, spring-forward gaps, and fall-back overlaps are
  explicit errors.

- Library shape for registry listing (bloodbank): removed `entry` from the
  library manifest, declared `caps: []` (smallest true set; see manifest),
  moved the example program to the `examples/` workspace member, and pinned
  the toolchain in `workspace.blood`.

- Tested with Blood 0.0.28.

## [0.2.0] - 2026-12-31


### Added

- Gettext PO and MO catalogs: `msgctxt` contexts, `msgid_plural`
  forms selected by each catalog's own `Plural-Forms` header
  expression (full C subset including bitwise and shift operators),
  fuzzy/obsolete/untranslated handling, and `catalog.to_mo()`.
- PO details: extracted comments (`#.`), previous-untranslated
  records (`#|`, `#~|`) exposed on entries, case-insensitive header
  keys, and `catalog.to_po()` round-trip writing.
- Charset transcoding for MO bytes and the new `parse_po_bytes` /
  `Translator.add_po_bytes`: UTF-8, US-ASCII, ISO-8859-1, and
  windows-1252.
- Loading a second gettext catalog into a locale merges it (later
  entries win) instead of replacing the first; obsolete entries no
  longer shadow live ones; plural entries with an empty first form
  still compile to MO with forms padded to `nplurals`.

### Changed

- Duplicate live entries, repeated `msgstr` directives, and plural
  form counts above the declared `nplurals` are parse errors,
  matching msgfmt.


## [0.1.0] - 2026-12-31


### Added

- Locale catalogs loaded from JSON, with nested keys flattened to dot paths.
- Translation lookup with a fallback chain and interpolation.
- Plural rules plus number, date, time, and currency formatting for `id-ID` and `en-US`.

Tested with Blood toolchain 0.0.28.
