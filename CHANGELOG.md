# Changelog

All notable changes to this package are documented in this file.
The format follows Keep a Changelog, and versions follow semantic versioning.

## [Unreleased]

- Audit hardening (BLOODSTACK-I18N-01..05): MessageFormat
  `format_selectordinal_message` aggregate output is capped at
  `MAX_CATALOG_BYTES` across literals, substitutions, and nested
  branches, and simple placeholders no longer rescan the whole
  template. PO parsing rejects comments/flags inside an entry,
  `#|` records inside an entry, non-canonical `msgstr[ 1]` /
  `msgstr[01]` indices, raw control bytes in strings, and `\x`
  escapes past two hex digits; tab-separated references split
  correctly. Catalog scale: header duplicate detection is linear
  with a 512-field cap, lookups use a built index, a gettext merge
  past the entry/decoded-byte budgets is refused whole, MO strings
  may not overlap the hash table, hash entries are validated, and
  a nonzero MO revision minor is rejected. `normalize_locale`
  rejects empty subtags and inner whitespace (`en--US`, `-en`,
  `en - US`); negotiation examines at most 1024 available entries;
  `placeholders` lists at most 1024 names while
  `placeholders_match` compares full sets. Breaking:
  `interpolate_html` now also entity-encodes space, tab, newline,
  CR, FF, `=`, backtick, and `/` in values and replaces
  `javascript:`/`vbscript:`/`data:` values with `#blocked`, so
  unquoted-attribute and URL contexts cannot be broken out of.
  Test fixtures resolve from both the package root and `examples/`.
  CI is pinned (checkout SHA, ubuntu-24.04) and runs the test suite
  from `examples/` plus `ci-smoke.sh`.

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
  grouping (`1,23,45,678`) applies to `en-IN` and the CLDR
  languages carrying the pattern, with `kn-IN`/`ur-IN` staying
  three-digit; CLDR ordinal categories (`ordinal_category`,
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
- Plural correctness against CLDR: hr/sr/bs and lv fractional counts
  read the CLDR f/v operands (sr 1.1 is `one`, lv 1.11 is `zero`),
  pt-PT has its own rule instead of folding into pt, vi follows
  CLDR 49 (`one` below 1 and at 1), es/it/ca gain exact-million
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
  against CLDR, ISO years zero-padded, `remove_entry` added.

- Accept-Language negotiation treats `q=0` as an explicit rejection:
  a covered locale is never selected through a broader range, `*`,
  or the default; the most specific covering range decides, a
  rejected default yields the first non-rejected available locale,
  and full rejection returns `""`. Malformed qvalues are skipped
  instead of reading as weight 1, and related tags rank by
  closeness, script subtags included.
- Plural categories follow the CLDR cardinal rules for every
  supported language, with test vectors per language: `fr`/`pt`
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
