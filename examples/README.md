# Example

`main.blood` in the package root is the runnable example. It loads an
English and an Indonesian JSON catalog, then prints a greeting in both
locales, pluralized cart lines, a message served through the fallback
chain, currency and number formatting, long dates, a Unix timestamp,
and gettext context and plural lookups from a PO catalog, and a
negotiated locale.

Run it from the package root:

```bash
cd examples && blood run
```

Expected output:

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

The same catalogs are kept as files in `../locales/en.json` and
`../locales/id.json`, ready to read from disk and pass to `add_json`.
