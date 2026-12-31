#!/usr/bin/env bash
# CI smoke for bloodstack-i18n: example output verbatim, and a clean
# consumer package running the README quick-start snippet verbatim
# through a path dependency.
# No CLI ships in examples/ (it is a runnable example program, not
# a CLI), so there are no CLI exit codes to pin beyond the
# example's own exit 0.
set -u
export PATH="$HOME/.blood/bin:$PATH"
BLOOD_BIN="${BLOOD_BIN:-blood}"
cd "$(dirname "$0")" || exit 1
TMP="$(mktemp -d /tmp/bloodstack-i18n-smoke.XXXXXX)"
trap 'rm -rf "$TMP"' EXIT
fails=0
expect_rc() { # wanted label command...
  local want="$1" label="$2"; shift 2
  "$@" > "$TMP/out.txt" 2> "$TMP/err.txt"
  local rc=$?
  if [ "$rc" -ne "$want" ]; then
    echo "SMOKE FAIL: $label: exit $rc, want $want"
    cat "$TMP/out.txt" "$TMP/err.txt"
    fails=$((fails+1))
  else
    echo "ok: $label (exit $rc)"
  fi
}

# CLDR label gate (NN06-2): unqualified CLDR claims on public
# surfaces fail closed; the self-test proves the gate can go red
# on bare-claim fixtures and on missing surfaces.
run_cldr_gate() { python3 cldr-label-gate.py && python3 cldr-label-gate.py --self-test; }
expect_rc 0 "cldr label gate + self-test" run_cldr_gate

# README example, verbatim output (README "Example" section).
run_example() { (cd examples && timeout 300 "$BLOOD_BIN" run); }
expect_rc 0 "example blood run" run_example
cat > "$TMP/expected-example.txt" <<'EOF'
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
EOF
diff -u "$TMP/expected-example.txt" "$TMP/out.txt" \
  || { echo "SMOKE FAIL: example output drifted"; fails=$((fails+1)); }

# Clean consumer: fresh package, path dependency on this library,
# README quick-start snippet verbatim as its main.
mkdir -p "$TMP/ws/consumer"
cp -r "$PWD" "$TMP/ws/bloodstack-i18n"
cat > "$TMP/ws/workspace.blood" <<'EOF'
Workspace {
    members: ["consumer", "bloodstack-i18n"]
    toolchain: "0.0.28"
}
EOF
cat > "$TMP/ws/consumer/package.blood" <<'EOF'
Package {
    name: "i18n_consumer"
    version: "0.1.0"
    entry: "app.main"
    caps: [.Stdio]
    deps: [
        Dep { name: "bloodstack_i18n", source: .Path { path: "../bloodstack-i18n" }, caps: [] }
    ]
}
EOF
cat > "$TMP/ws/consumer/main.blood" <<'EOF'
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
EOF
run_consumer() { (cd "$TMP/ws/consumer" && timeout 300 "$BLOOD_BIN" run); }
expect_rc 0 "clean consumer blood run" run_consumer
cat > "$TMP/expected-consumer.txt" <<'EOF'
Halo, Ana!
2.500 barang
EOF
diff -u "$TMP/expected-consumer.txt" "$TMP/out.txt" \
  || { echo "SMOKE FAIL: consumer quick-start output drifted from README"; fails=$((fails+1)); }

echo "i18n smoke: $fails failure(s)"
[ "$fails" -eq 0 ]
