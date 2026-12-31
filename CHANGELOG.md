# Changelog

All notable changes to this package are documented in this file.
The format follows Keep a Changelog, and versions follow semantic versioning.

## [Unreleased]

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
