# Changelog

All notable changes to this package are documented in this file.
The format follows Keep a Changelog, and versions follow semantic versioning.

## [Unreleased]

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
