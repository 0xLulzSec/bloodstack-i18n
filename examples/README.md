# Example

`main.blood` in this directory (`examples/main.blood`) is the
runnable example; there is no runnable program at the package root,
whose manifest declares the library (`caps: []`, no entry). This
directory's `package.blood` declares the example as its own consumer
package (entry `bloodstack_i18n.main`, caps `[.Stdio]`, path
dependency on `..` with `caps: []`). It loads an
English and an Indonesian JSON catalog, then prints a greeting in both
locales, pluralized cart lines, a message served through the fallback
chain, currency and number formatting, long dates, a Unix timestamp,
and gettext context and plural lookups from a PO catalog, and a
negotiated locale.

From the package root:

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

The catalogs above are embedded as strings in `main.blood`; the
example reads no files, which is why its manifest needs no `.Fs`
capability. The same catalogs are also kept as files in
`../locales/en.json` and `../locales/id.json` for consumers that
prefer to read them from disk and pass the contents to `add_json`
(that reading, and the `.Fs` capability for it, would be the
consumer's own).
