package main

import (
	"archive/zip"
	"bytes"
	"encoding/binary"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func fakePkg(t *testing.T, data map[string][]byte, m Manifest) *Package {
	t.Helper()
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	for n, b := range data {
		f, e := z.Create(n)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = f.Write(b); e != nil {
			t.Fatal(e)
		}
	}
	if e := z.Close(); e != nil {
		t.Fatal(e)
	}
	r, e := zip.NewReader(bytes.NewReader(buf.Bytes()), int64(buf.Len()))
	if e != nil {
		t.Fatal(e)
	}
	p := &Package{Files: map[string]*zip.File{}, Manifest: m, ManifestHash: "test-manifest"}
	for _, f := range r.File {
		p.Files[f.Name] = f
	}
	return p
}
func put(t *testing.T, path string, b []byte) {
	t.Helper()
	if e := os.MkdirAll(filepath.Dir(path), 0700); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(path, b, 0600); e != nil {
		t.Fatal(e)
	}
}
func ops(t *testing.T, s string) [][]json.RawMessage {
	t.Helper()
	var out [][]json.RawMessage
	if e := json.Unmarshal([]byte(s), &out); e != nil {
		t.Fatal(e)
	}
	return out
}
func fixturePAR(b1, b2 []byte, alias bool) []byte {
	const d = 1
	const n = 2
	const do = 224
	const no = 256
	out := make([]byte, 6144)
	copy(out, []byte{'P', 'A', 'R', 'C', 2, 1})
	for i, v := range []uint32{d, do, n, no} {
		binary.BigEndian.PutUint32(out[16+i*4:], v)
	}
	copy(out[32:], ".")
	copy(out[96:], "one")
	copy(out[160:], "two")
	binary.BigEndian.PutUint32(out[do+8:], 2)
	o2 := 4096
	if alias {
		o2 = 2048
	}
	for j, p := range []struct {
		b []byte
		o int
	}{{b1, 2048}, {b2, o2}} {
		for k, v := range []uint32{0, uint32(len(p.b)), uint32(len(p.b)), uint32(p.o)} {
			binary.BigEndian.PutUint32(out[no+j*32+k*4:], v)
		}
		copy(out[p.o:], p.b)
	}
	return out
}
func TestDeltaStockVsTranslated(t *testing.T) {
	stock := []byte("abcdefgh")
	translated := []byte("ABcdeFGh")
	lit := []byte("XY")
	wantStock := []byte("XYcdef")
	wantPrior := []byte("XYcdeF")
	p := fakePkg(t, map[string][]byte{"p": lit}, Manifest{})
	s := Step{Kind: "delta", Stock: hash(stock), Sources: []string{hash(stock), hash(translated)}, Ops: ops(t, `[["data",2],["copy",2,4]]`), Payload: "p", PayloadSHA: hash(lit), Size: 6, After: hash(wantStock)}
	v, e := deltaEdit(stock, hash(stock), s, p)
	if e != nil || !bytes.Equal(v, wantStock) {
		t.Fatalf("stock: %v %q", e, v)
	}
	s.After = hash(wantPrior)
	v, e = deltaEdit(translated, hash(translated), s, p)
	if e != nil || !bytes.Equal(v, wantPrior) {
		t.Fatalf("previous: %v %q", e, v)
	}
	s.Ops = ops(t, `[["data",2],["copy",10,4]]`)
	if _, e = deltaEdit(stock, hash(stock), s, p); e == nil {
		t.Fatal("bounds not rejected")
	}
}
func TestPARMemberTransform(t *testing.T) {
	old := fixturePAR([]byte("one"), []byte("two"), false)
	newraw := []byte("new member")
	want := append(append([]byte(nil), old...), newraw...)
	want = append(want, make([]byte, (-len(want))&2047)...)
	for i, v := range []uint32{0, uint32(len(newraw)), uint32(len(newraw)), 6144} {
		binary.BigEndian.PutUint32(want[256+4*i:], v)
	}
	p := fakePkg(t, map[string][]byte{"new": newraw}, Manifest{})
	step := Step{Before: hash(old), After: hash(want), SourceSize: len(old), Members: []Member{{Name: "./one", Before: hash([]byte("one")), After: hash(newraw), Length: len(newraw), Payload: "new"}}}
	got, e := memberEdit(old, step, p)
	if e != nil || !bytes.Equal(got, want) {
		t.Fatalf("%v", e)
	}
	step.After = strings.Repeat("0", 64)
	if _, e = memberEdit(old, step, p); e == nil {
		t.Fatal("wrong stage hash accepted")
	}
	step.Before = hash([]byte("bogus"))
	if _, e = memberEdit([]byte("bogus"), step, p); e == nil {
		t.Fatal("bad PAR accepted")
	}
}
func TestPARSharedShortAppend(t *testing.T) {
	old := fixturePAR([]byte("same"), []byte("same"), true)
	raw := []byte("X")
	want := append(append([]byte(nil), old...), raw...)
	want = append(want, make([]byte, (-len(want))&2047)...)
	for i, v := range []uint32{0, 1, 1, 6144} {
		binary.BigEndian.PutUint32(want[256+i*4:], v)
	}
	p := fakePkg(t, map[string][]byte{"new": raw}, Manifest{})
	s := Step{Before: hash(old), After: hash(want), SourceSize: len(old), Members: []Member{{Name: "./one", Before: hash([]byte("same")), After: hash(raw), Length: 1, Payload: "new"}}}
	got, e := memberEdit(old, s, p)
	if e != nil || !bytes.Equal(got, want) {
		t.Fatalf("%v", e)
	}
	s.NoAliasAppend = true
	if _, e = memberEdit(old, s, p); e == nil {
		t.Fatal("shared single-member case accepted")
	}
}
func TestInstallAndRestore(t *testing.T) {
	d := t.TempDir()
	game := filepath.Join(d, "игра")
	backup := filepath.Join(d, "резерв")
	exe := []byte("exact executable")
	orig := []byte("stock resource")
	newer := []byte("translated resource")
	dll := []byte("proxy DLL")
	put(t, filepath.Join(game, "Yakuza3.exe"), exe)
	put(t, filepath.Join(game, "data", "x.par"), orig)
	put(t, filepath.Join(game, "savegame.sav"), []byte("save untouched"))
	m := Manifest{Version: "fixture", Exe: hash(exe), Targets: []Target{{Path: "data/x.par", Target: hash(newer), Accepted: []string{hash(orig)}, Steps: []Step{{Kind: "full", After: hash(newer), Payload: "translated", PayloadSHA: hash(newer), Size: len(newer)}}}, {Path: "dinput8.dll", Target: hash(dll), AllowAbsent: true, Steps: []Step{{Kind: "full", After: hash(dll), Payload: "dll", PayloadSHA: hash(dll), Size: len(dll)}}}}}
	p := fakePkg(t, map[string][]byte{"translated": newer, "dll": dll}, m)
	if e := execute(p, game, backup, "check"); e != nil {
		t.Fatal(e)
	}
	if _, e := os.Stat(backup); !os.IsNotExist(e) {
		t.Fatal("check changed backup")
	}
	if e := execute(p, game, backup, "install"); e != nil {
		t.Fatal(e)
	}
	if e := execute(p, game, backup, "test"); e != nil {
		t.Fatal(e)
	}
	if e := execute(p, game, backup, "install"); e != nil {
		t.Fatal("idempotence", e)
	}
	if e := execute(p, game, backup, "restore"); e != nil {
		t.Fatal(e)
	}
	if e := verifyHash(filepath.Join(game, "data", "x.par"), hash(orig)); e != nil {
		t.Fatal(e)
	}
	if e := verifyHash(filepath.Join(game, "dinput8.dll"), ""); e != nil {
		t.Fatal(e)
	}
	if e := verifyHash(filepath.Join(game, "Yakuza3.exe"), hash(exe)); e != nil {
		t.Fatal(e)
	}
	if e := verifyHash(filepath.Join(game, "savegame.sav"), hash([]byte("save untouched"))); e != nil {
		t.Fatal(e)
	}
}
func TestUnknownAndBadPayloadFailBeforeCommit(t *testing.T) {
	d := t.TempDir()
	g := filepath.Join(d, "game")
	b := filepath.Join(d, "backup")
	exe := []byte("exe")
	x := []byte("stock")
	y := []byte("translated")
	put(t, filepath.Join(g, "Yakuza3.exe"), exe)
	put(t, filepath.Join(g, "data", "x"), x)
	put(t, filepath.Join(g, "data", "y"), x)
	row := func(name string) Target {
		return Target{Path: name, Target: hash(y), Accepted: []string{hash(x)}, Steps: []Step{{Kind: "full", After: hash(y), Payload: "bad", PayloadSHA: hash(y), Size: len(y)}}}
	}
	p := fakePkg(t, map[string][]byte{"bad": []byte("malformed")}, Manifest{Exe: hash(exe), Targets: []Target{row("data/x"), row("data/y")}})
	if e := execute(p, g, b, "install"); e == nil {
		t.Fatal("bad payload accepted")
	}
	if e := verifyHash(filepath.Join(g, "data", "x"), hash(x)); e != nil {
		t.Fatal(e)
	}
	if _, e := os.Stat(filepath.Join(b, "journal.json")); !os.IsNotExist(e) {
		t.Fatal("journal created before payload validation")
	}
	put(t, filepath.Join(g, "data", "y"), []byte("third-party"))
	if e := execute(p, g, b, "install"); e == nil {
		t.Fatal("unknown file accepted")
	}
	if e := verifyHash(filepath.Join(g, "data", "y"), hash([]byte("third-party"))); e != nil {
		t.Fatal(e)
	}
}
