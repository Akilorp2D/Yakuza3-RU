// Yui Yakuza 3 RU installer. Go standard library only. Exact hash gates;
// no game EXE, original game files, or save edits are bundled or written.
package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"strings"
	"time"
)

var manifestSHA = "DEV_NOT_PINNED"
var payloadSHA = "DEV_NOT_PINNED"

const marker = "YUI3RUPAYLOAD-V1" // fixed 15 bytes + little endian offset footer
const maxFile = 650 * 1024 * 1024

type Manifest struct {
	Version string   `json:"version"`
	Exe     string   `json:"exe"`
	Targets []Target `json:"targets"`
}
type Target struct {
	Path        string   `json:"path"`
	Target      string   `json:"target"`
	Accepted    []string `json:"accepted"`
	AllowAbsent bool     `json:"allow_absent"`
	Steps       []Step   `json:"steps"`
}
type Step struct {
	Kind          string              `json:"kind"`
	Before        string              `json:"before"`
	After         string              `json:"after"`
	Payload       string              `json:"payload"`
	PayloadSHA    string              `json:"payload_sha"`
	Size          int                 `json:"size"`
	Stock         string              `json:"stock"`
	Sources       []string            `json:"sources"`
	Ops           [][]json.RawMessage `json:"ops"`
	SourceSize    int                 `json:"source_size"`
	Members       []Member            `json:"members"`
	NoAliasAppend bool                `json:"no_alias_append"`
}
type Member struct {
	Name      string  `json:"name"`
	Before    string  `json:"before"`
	After     string  `json:"after"`
	Flags     uint32  `json:"flags"`
	Length    int     `json:"length"`
	Payload   string  `json:"payload"`
	OldFlags  *uint32 `json:"old_flags"`
	OldLength *int    `json:"old_length"`
	Offset    *int    `json:"offset"`
}
type Entry struct {
	Record int
	Flags  uint32
	Length int
	Packed int
	Offset int
}
type Package struct {
	Files        map[string]*zip.File
	Manifest     Manifest
	ManifestHash string
	Handle       *os.File
}
type Journal struct {
	Version, Game, Manifest, State string
	Files                          []Backup
}
type Backup struct{ Path, Before, After, Backup string }

func check(v bool, msg string) error {
	if !v {
		return errors.New(msg)
	}
	return nil
}
func hash(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func fileHash(p string) (string, error) {
	f, e := os.Open(p)
	if os.IsNotExist(e) {
		return "", nil
	}
	if e != nil {
		return "", e
	}
	defer f.Close()
	i, e := f.Stat()
	if e != nil || !i.Mode().IsRegular() {
		return "", fmt.Errorf("not regular: %s", p)
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return "", e
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}
func has(a []string, b string) bool {
	for _, x := range a {
		if x == b {
			return true
		}
	}
	return false
}
func safeRel(rel string) bool {
	if rel == "" || strings.ContainsAny(rel, "\\:\x00") || strings.HasPrefix(rel, "/") {
		return false
	}
	for _, x := range strings.Split(rel, "/") {
		if x == "" || x == "." || x == ".." {
			return false
		}
	}
	return true
}
func safePath(p string) error {
	p, e := filepath.Abs(p)
	if e != nil {
		return e
	}
	for {
		x, e := os.Lstat(p)
		if e == nil {
			if x.Mode()&os.ModeSymlink != 0 || isReparse(x) {
				return fmt.Errorf("reparse/symlink forbidden: %s", p)
			}
		} else if !os.IsNotExist(e) {
			return e
		}
		next := filepath.Dir(p)
		if next == p {
			break
		}
		p = next
	}
	return nil
}
func under(root, rel string) (string, error) {
	if !safeRel(rel) {
		return "", fmt.Errorf("unsafe relative path: %q", rel)
	}
	p := filepath.Join(root, filepath.FromSlash(rel))
	return p, safePath(p)
}
func separated(a, b string) bool {
	ra, e := filepath.Rel(a, b)
	if e == nil && (ra == "." || (!strings.HasPrefix(ra, ".."+string(filepath.Separator)) && ra != "..")) {
		return false
	}
	rb, e := filepath.Rel(b, a)
	if e == nil && (rb == "." || (!strings.HasPrefix(rb, ".."+string(filepath.Separator)) && rb != "..")) {
		return false
	}
	return true
}
func verifyHash(p, want string) error {
	v, e := fileHash(p)
	if e != nil {
		return e
	}
	if v != want {
		return fmt.Errorf("SHA-256 mismatch %s: %s != %s", p, v, want)
	}
	return nil
}
func readBounded(r io.Reader, n int64) ([]byte, error) {
	if n < 0 || n > maxFile {
		return nil, fmt.Errorf("invalid file size %d", n)
	}
	b, e := io.ReadAll(io.LimitReader(r, n+1))
	if e != nil {
		return nil, e
	}
	if int64(len(b)) != n {
		return nil, fmt.Errorf("size mismatch %d != %d", len(b), n)
	}
	return b, nil
}
func (p *Package) get(n, h string) ([]byte, error) {
	if !safeRel(n) {
		return nil, fmt.Errorf("invalid payload path")
	}
	f := p.Files[n]
	if f == nil {
		return nil, fmt.Errorf("missing payload %s", n)
	}
	r, e := f.Open()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	b, e := readBounded(r, int64(f.UncompressedSize64))
	if e != nil {
		return nil, e
	}
	if h != "" && hash(b) != h {
		return nil, fmt.Errorf("payload SHA mismatch %s", n)
	}
	return b, nil
}
func openPackage(exe, payload string) (*Package, error) {
	if payload == "" {
		payload = exe
	}
	f, e := os.Open(payload)
	if e != nil {
		return nil, e
	}
	fail := func(e error) (*Package, error) { f.Close(); return nil, e }
	st, e := f.Stat()
	if e != nil {
		return fail(e)
	}
	start, end := int64(0), st.Size()
	if payload == exe {
		footer := make([]byte, len(marker)+8)
		if end < int64(len(footer)) {
			return fail(errors.New("installer payload footer missing"))
		}
		if _, e = f.ReadAt(footer, end-int64(len(footer))); e != nil || string(footer[:len(marker)]) != marker {
			return fail(errors.New("installer payload footer missing"))
		}
		start = int64(binary.LittleEndian.Uint64(footer[len(marker):]))
		end -= int64(len(footer))
		if start < 1 || start >= end {
			return fail(errors.New("installer payload offset"))
		}
	}
	if end-start > 512*1024*1024 {
		return fail(errors.New("payload exceeds limit"))
	}
	r := io.NewSectionReader(f, start, end-start)
	digest := sha256.New()
	if _, e = io.Copy(digest, r); e != nil {
		return fail(e)
	}
	if hex.EncodeToString(digest.Sum(nil)) != payloadSHA {
		return fail(errors.New("installer payload hash mismatch"))
	}
	z, e := zip.NewReader(io.NewSectionReader(f, start, end-start), end-start)
	if e != nil {
		return fail(e)
	}
	p := &Package{Files: map[string]*zip.File{}, Handle: f}
	for _, x := range z.File {
		if !safeRel(x.Name) || p.Files[x.Name] != nil || x.FileInfo().IsDir() {
			return fail(fmt.Errorf("bad ZIP member %s", x.Name))
		}
		p.Files[x.Name] = x
	}
	raw, e := p.get("manifest.json", manifestSHA)
	if e != nil {
		return fail(e)
	}
	p.ManifestHash = hash(raw)
	if e = json.Unmarshal(raw, &p.Manifest); e != nil {
		return fail(e)
	}
	seen := map[string]bool{}
	for _, t := range p.Manifest.Targets {
		if !safeRel(t.Path) || seen[t.Path] || !(strings.HasPrefix(t.Path, "data/") || t.Path == "dinput8.dll" || t.Path == "YuiRuntime.ini") || len(t.Steps) == 0 || t.Steps[len(t.Steps)-1].After != t.Target {
			return fail(fmt.Errorf("invalid target %s", t.Path))
		}
		seen[t.Path] = true
	}
	if len(seen) != 21 {
		return fail(errors.New("unexpected release target count"))
	}
	return p, nil
}
func u32(b []byte, i int) (uint32, error) {
	if i < 0 || i > len(b)-4 {
		return 0, errors.New("PAR bounds")
	}
	return binary.BigEndian.Uint32(b[i : i+4]), nil
}
func parsePAR(b []byte) (map[string]Entry, error) {
	if len(b) < 32 || !bytes.Equal(b[:6], []byte{'P', 'A', 'R', 'C', 2, 1}) {
		return nil, errors.New("PAR header")
	}
	a := make([]int, 4)
	for i := range a {
		x, _ := u32(b, 16+4*i)
		a[i] = int(x)
	}
	d, do, n, no := a[0], a[1], a[2], a[3]
	if d < 1 || n < 1 || d+n > 100000 || do != (d+n)*64+32 || no != d*32+do || no+n*32 > len(b) {
		return nil, errors.New("PAR directory layout")
	}
	names := make([]string, d+n)
	for i := range names {
		r := b[32+64*i : 96+64*i]
		x := bytes.IndexByte(r, 0)
		if x < 0 {
			x = len(r)
		}
		names[i] = string(r[:x])
		if names[i] == "" || strings.ContainsAny(names[i], "/\\\x00") {
			return nil, errors.New("PAR name")
		}
	}
	entries := map[string]Entry{}
	seen := map[int]bool{}
	var visit func(int, string) error
	visit = func(i int, base string) error {
		if i < 0 || i >= d || seen[i] {
			return errors.New("PAR directory cycle")
		}
		seen[i] = true
		base += names[i] + "/"
		vals := make([]int, 4)
		for j := range vals {
			x, e := u32(b, do+i*32+j*4)
			if e != nil {
				return e
			}
			vals[j] = int(x)
		}
		dc, ds, fc, fs := vals[0], vals[1], vals[2], vals[3]
		if dc > d-ds || ds > d || fc > n-fs || fs > n {
			return errors.New("PAR directory range")
		}
		for j := fs; j < fs+fc; j++ {
			pos := no + 32*j
			v := make([]uint32, 4)
			for k := range v {
				v[k], _ = u32(b, pos+4*k)
			}
			e := Entry{pos, v[0], int(v[1]), int(v[2]), int(v[3])}
			size := e.Length
			if e.Flags&0x80000000 != 0 {
				size = e.Packed
			}
			name := base + names[d+j]
			if _, ok := entries[name]; ok || e.Offset < no+32*n || e.Offset > len(b) || size < 0 || size > len(b)-e.Offset {
				return errors.New("PAR member bounds/duplicate")
			}
			entries[name] = e
		}
		for j := ds; j < ds+dc; j++ {
			if e := visit(j, base); e != nil {
				return e
			}
		}
		return nil
	}
	if e := visit(0, ""); e != nil {
		return nil, e
	}
	if len(entries) != n {
		return nil, errors.New("PAR member count")
	}
	return entries, nil
}
func (e Entry) raw(b []byte) []byte {
	n := e.Length
	if e.Flags&0x80000000 != 0 {
		n = e.Packed
	}
	return b[e.Offset : e.Offset+n]
}
func memberEdit(old []byte, s Step, p *Package) ([]byte, error) {
	if hash(old) != s.Before || len(old) != s.SourceSize {
		return nil, errors.New("PAR stage initial hash/size mismatch")
	}
	es, e := parsePAR(old)
	if e != nil {
		return nil, e
	}
	out := append([]byte(nil), old...)
	changed := map[string]Member{}
	sort.Slice(s.Members, func(i, j int) bool { return s.Members[i].Name < s.Members[j].Name })
	for _, m := range s.Members {
		v, ok := es[m.Name]
		if !ok || changed[m.Name].Name != "" || hash(v.raw(old)) != m.Before {
			return nil, fmt.Errorf("PAR source resource mismatch %s", m.Name)
		}
		if m.Offset != nil && v.Offset != *m.Offset || m.OldFlags != nil && v.Flags != *m.OldFlags || m.OldLength != nil && v.Length != *m.OldLength {
			return nil, fmt.Errorf("PAR original header mismatch")
		}
		raw, e := p.get(m.Payload, m.After)
		if e != nil {
			return nil, e
		}
		if m.Flags != 0 || m.Length != len(raw) {
			return nil, errors.New("unsupported new member encoding")
		}
		size := len(v.raw(old))
		shared := false
		for name, x := range es {
			if name != m.Name && x.Offset < v.Offset+size && v.Offset < x.Offset+len(x.raw(old)) {
				shared = true
				break
			}
		}
		if s.NoAliasAppend && shared {
			return nil, errors.New("unexpected shared member on single-member stage")
		}
		off := v.Offset
		if !shared && len(raw) <= size {
			copy(out[off:off+size], make([]byte, size))
			copy(out[off:], raw)
		} else {
			off = (len(out) + 2047) &^ 2047
			out = append(out, make([]byte, off-len(out))...)
			out = append(out, raw...)
			out = append(out, make([]byte, (-len(out))&2047)...)
		}
		if len(out) > maxFile {
			return nil, errors.New("PAR exceeds limit")
		}
		for i, k := range []uint32{m.Flags, uint32(m.Length), uint32(len(raw)), uint32(off)} {
			binary.BigEndian.PutUint32(out[v.Record+i*4:], k)
		}
		changed[m.Name] = m
	}
	after, e := parsePAR(out)
	if e != nil {
		return nil, e
	}
	if len(after) != len(es) {
		return nil, errors.New("PAR catalog changed")
	}
	for n, v := range es {
		a, ok := after[n]
		if !ok {
			return nil, errors.New("PAR missing unchanged member")
		}
		m, ok := changed[n]
		if ok {
			if hash(a.raw(out)) != m.After || a.Length != m.Length || a.Flags != m.Flags {
				return nil, errors.New("PAR member verification")
			}
		} else if a != v || !bytes.Equal(a.raw(out), v.raw(old)) {
			return nil, errors.New("PAR unrelated member changed")
		}
	}
	if hash(out) != s.After {
		return nil, fmt.Errorf("PAR final hash mismatch got %s want %s", hash(out), s.After)
	}
	return out, nil
}
func deltaEdit(old []byte, oldhash string, s Step, p *Package) ([]byte, error) {
	if !has(s.Sources, oldhash) {
		return nil, errors.New("unknown stock/previous input for delta")
	}
	lit, e := p.get(s.Payload, s.PayloadSHA)
	if e != nil {
		return nil, e
	}
	if s.Size < 1 || s.Size > maxFile {
		return nil, errors.New("delta size")
	}
	out := make([]byte, 0, s.Size)
	pos := 0
	for _, op := range s.Ops {
		var typ string
		if len(op) < 2 || json.Unmarshal(op[0], &typ) != nil {
			return nil, errors.New("delta operation")
		}
		var n, a int
		if typ == "data" && len(op) == 2 {
			if json.Unmarshal(op[1], &n) != nil || n < 1 || n > len(lit)-pos || n > s.Size-len(out) {
				return nil, errors.New("delta literal bounds")
			}
			out = append(out, lit[pos:pos+n]...)
			pos += n
		} else if typ == "copy" && len(op) == 3 {
			if json.Unmarshal(op[1], &a) != nil || json.Unmarshal(op[2], &n) != nil {
				return nil, errors.New("delta copy operands")
			}
			if oldhash != s.Stock {
				a = len(out)
			}
			if a < 0 || a > len(old) || n < 1 || n > len(old)-a || n > s.Size-len(out) {
				return nil, errors.New("delta copy bounds")
			}
			out = append(out, old[a:a+n]...)
		} else {
			return nil, errors.New("delta operation kind")
		}
	}
	if pos != len(lit) || len(out) != s.Size || hash(out) != s.After {
		return nil, errors.New("delta final hash/size mismatch")
	}
	return out, nil
}
func prepare(t Target, src string, h string, p *Package) ([]byte, error) {
	if h == t.Target {
		return nil, nil
	}
	if !(has(t.Accepted, h) || h == "" && t.AllowAbsent) {
		return nil, fmt.Errorf("неизвестная версия %s: %s", t.Path, h)
	}
	var data []byte
	var e error
	start := 0
	if t.Steps[0].Kind != "full" {
		data, e = os.ReadFile(src)
		if e != nil {
			return nil, e
		}
		if hash(data) != h {
			return nil, errors.New("source changed while preparing")
		}
		for j, s := range t.Steps {
			if h == s.After {
				start = j + 1
			}
		}
	}
	for _, s := range t.Steps[start:] {
		switch s.Kind {
		case "full":
			data, e = p.get(s.Payload, s.PayloadSHA)
			if e == nil && len(data) != s.Size {
				e = errors.New("full size mismatch")
			}
		case "delta":
			data, e = deltaEdit(data, hash(data), s, p)
		case "members":
			data, e = memberEdit(data, s, p)
		default:
			e = errors.New("unknown step")
		}
		if e != nil {
			return nil, fmt.Errorf("%s: %w", t.Path, e)
		}
		if hash(data) != s.After {
			return nil, errors.New("step hash mismatch")
		}
	}
	if hash(data) != t.Target {
		return nil, errors.New("target hash mismatch")
	}
	return data, nil
}
func writeNewFile(p string, b []byte) error {
	if e := safePath(p); e != nil {
		return e
	}
	f, e := os.OpenFile(p, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		return e
	}
	_, e = f.Write(b)
	if e == nil {
		e = f.Sync()
	}
	c := f.Close()
	if e != nil {
		return e
	}
	return c
}
func copyChecked(src, dst, h string) error {
	if e := safePath(src); e != nil {
		return e
	}
	if e := safePath(dst); e != nil {
		return e
	}
	a, e := os.Open(src)
	if e != nil {
		return e
	}
	defer a.Close()
	b, e := os.OpenFile(dst, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		return e
	}
	_, e = io.Copy(b, a)
	if e == nil {
		e = b.Sync()
	}
	c := b.Close()
	if e != nil {
		return e
	}
	if c != nil {
		return c
	}
	return verifyHash(dst, h)
}
func replaceFrom(src, dst, want string) error {
	if e := safePath(dst); e != nil {
		return e
	}
	tmp, e := os.CreateTemp(filepath.Dir(dst), ".Yui-RU-")
	if e != nil {
		return e
	}
	name := tmp.Name()
	tmp.Close()
	os.Remove(name)
	defer os.Remove(name)
	if e = copyChecked(src, name, want); e != nil {
		return e
	}
	if e = os.Rename(name, dst); e != nil {
		return e
	}
	return verifyHash(dst, want)
}
func atomicJournal(path string, j Journal) error {
	b, e := json.MarshalIndent(j, "", "  ")
	if e != nil {
		return e
	}
	f, e := os.CreateTemp(filepath.Dir(path), ".journal-")
	if e != nil {
		return e
	}
	name := f.Name()
	defer os.Remove(name)
	if _, e = f.Write(b); e == nil {
		e = f.Sync()
	}
	c := f.Close()
	if e != nil {
		return e
	}
	if c != nil {
		return c
	}
	return os.Rename(name, path)
}
func loadJournal(path string, p *Package, game, backup string) (Journal, error) {
	var j Journal
	raw, e := os.ReadFile(path)
	if e != nil {
		return j, e
	}
	if e = json.Unmarshal(raw, &j); e != nil {
		return j, e
	}
	if !strings.EqualFold(j.Game, game) || j.Manifest != p.ManifestHash || j.State != "PREPARED" && j.State != "INSTALLED" && j.State != "RESTORED" {
		return j, errors.New("journal identity/state mismatch")
	}
	by := map[string]Target{}
	for _, t := range p.Manifest.Targets {
		by[t.Path] = t
	}
	seen := map[string]bool{}
	for _, f := range j.Files {
		t, ok := by[f.Path]
		if !ok || seen[f.Path] || f.After != t.Target || f.Before == f.After || !(has(t.Accepted, f.Before) || f.Before == "" && t.AllowAbsent) {
			return j, errors.New("invalid journal target")
		}
		seen[f.Path] = true
		if f.Before != "" {
			b, e := under(backup, f.Backup)
			if e != nil {
				return j, e
			}
			if e = verifyHash(b, f.Before); e != nil {
				return j, e
			}
		} else if f.Backup != "" {
			return j, errors.New("unexpected backup for absent input")
		}
	}
	return j, nil
}
func restore(j Journal, p *Package, game, backup, jp string) error {
	if e := closed(); e != nil {
		return e
	}
	for _, r := range j.Files {
		dst, e := under(game, r.Path)
		if e != nil {
			return e
		}
		cur, e := fileHash(dst)
		if e != nil {
			return e
		}
		if cur != r.Before && cur != r.After {
			return fmt.Errorf("стороннее изменение %s; откат не начат", r.Path)
		}
	}
	for k := len(j.Files) - 1; k >= 0; k-- {
		r := j.Files[k]
		dst, _ := under(game, r.Path)
		cur, e := fileHash(dst)
		if e != nil {
			return e
		}
		if cur == r.Before {
			continue
		}
		if cur != r.After {
			return fmt.Errorf("файл изменился %s", r.Path)
		}
		if e = closed(); e != nil {
			return e
		}
		if r.Before == "" {
			if e = os.Remove(dst); e != nil {
				return e
			}
		} else {
			src, e := under(backup, r.Backup)
			if e != nil {
				return e
			}
			if e = replaceFrom(src, dst, r.Before); e != nil {
				return e
			}
		}
		if e = verifyHash(dst, r.Before); e != nil {
			return e
		}
		fmt.Println("Восстановлен:", r.Path)
	}
	j.State = "RESTORED"
	return atomicJournal(jp, j)
}
func execute(p *Package, game, backup, mode string) error {
	var e error
	game, e = filepath.Abs(game)
	if e != nil {
		return e
	}
	backup, e = filepath.Abs(backup)
	if e != nil {
		return e
	}
	if !separated(game, backup) {
		return errors.New("backup must be outside game")
	}
	if e = safePath(game); e != nil {
		return e
	}
	if e = safePath(backup); e != nil {
		return e
	}
	if _, e = os.Lstat(filepath.Join(game, "Yui-AB-asset-switch.lock")); e == nil {
		return errors.New("BLOCKED: active or unfinished A/B asset transaction")
	} else if !os.IsNotExist(e) {
		return e
	}
	exe, e := under(game, "Yakuza3.exe")
	if e != nil {
		return e
	}
	if e = verifyHash(exe, p.Manifest.Exe); e != nil {
		return fmt.Errorf("Неподдерживаемая версия игры: %w", e)
	}
	jp := filepath.Join(backup, "journal.json")
	if e = safePath(jp); e != nil {
		return e
	}
	if mode == "restore" {
		j, e := loadJournal(jp, p, game, backup)
		if e != nil {
			return e
		}
		return restore(j, p, game, backup, jp)
	}
	if mode == "install" || mode == "check" {
		if e = closed(); e != nil {
			return e
		}
	}
	var changes []Backup
	for _, t := range p.Manifest.Targets {
		dst, e := under(game, t.Path)
		if e != nil {
			return e
		}
		h, e := fileHash(dst)
		if e != nil {
			return e
		}
		if h == t.Target {
			fmt.Println("PASS:", t.Path)
			continue
		}
		if mode == "test" {
			return fmt.Errorf("Не совпадает установленный файл %s", t.Path)
		}
		if !has(t.Accepted, h) && !(h == "" && t.AllowAbsent) {
			return fmt.Errorf("BLOCKED: неизвестная версия %s; SHA=%s", t.Path, h)
		}
		changes = append(changes, Backup{Path: t.Path, Before: h, After: t.Target})
		fmt.Println("Совместим:", t.Path)
	}
	if mode == "test" || len(changes) == 0 {
		fmt.Println("STATIC PASS; реальные экраны отдельно")
		return nil
	}
	if mode == "check" {
		fmt.Println("PASS: совместимость; файлы игры не изменены")
		return nil
	}
	if mode != "install" {
		return errors.New("unknown mode")
	}
	if _, e = os.Stat(jp); e == nil {
		j, e := loadJournal(jp, p, game, backup)
		if e != nil {
			return e
		}
		if j.State != "RESTORED" {
			return errors.New("Незавершённая предыдущая установка; выполните restore")
		}
		return errors.New("Резервная папка уже использована; выберите новую")
	} else if !os.IsNotExist(e) {
		return e
	}
	if e = os.MkdirAll(backup, 0700); e != nil {
		return e
	}
	work, e := os.MkdirTemp(backup, "stage-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(work)
	original, e := os.MkdirTemp(backup, "original-")
	if e != nil {
		return e
	}
	tmap := map[string]Target{}
	for _, t := range p.Manifest.Targets {
		tmap[t.Path] = t
	}
	for i, r := range changes {
		dst, _ := under(game, r.Path)
		if e = verifyHash(dst, r.Before); e != nil {
			return e
		}
		b, e := prepare(tmap[r.Path], dst, r.Before, p)
		if e != nil {
			return e
		}
		stage := filepath.Join(work, fmt.Sprintf("%02d.after", i))
		if e = writeNewFile(stage, b); e != nil {
			return e
		}
		b = nil
		if e = verifyHash(stage, r.After); e != nil {
			return e
		}
		if r.Before != "" {
			bak := filepath.Join(original, fmt.Sprintf("%02d.before", i))
			if e = copyChecked(dst, bak, r.Before); e != nil {
				return e
			}
			rel, e := filepath.Rel(backup, bak)
			if e != nil {
				return e
			}
			changes[i].Backup = filepath.ToSlash(rel)
		}
		fmt.Println("Подготовлен:", r.Path)
	}
	j := Journal{p.Manifest.Version, game, p.ManifestHash, "PREPARED", changes}
	if e = atomicJournal(jp, j); e != nil {
		return e
	}
	if e = closed(); e != nil {
		return e
	}
	for i, r := range changes {
		dst, _ := under(game, r.Path)
		if e = closed(); e == nil {
			e = verifyHash(dst, r.Before)
		}
		if e == nil {
			e = replaceFrom(filepath.Join(work, fmt.Sprintf("%02d.after", i)), dst, r.After)
		}
		if e != nil {
			err := restore(j, p, game, backup, jp)
			return fmt.Errorf("Установка прервана: %v; автоматический откат: %v", e, err)
		}
		fmt.Println("Установлен:", r.Path)
	}
	for _, t := range p.Manifest.Targets {
		dst, _ := under(game, t.Path)
		if e = verifyHash(dst, t.Target); e != nil {
			err := restore(j, p, game, backup, jp)
			return fmt.Errorf("Итоговая проверка: %v; откат: %v", e, err)
		}
	}
	j.State = "INSTALLED"
	if e = atomicJournal(jp, j); e != nil {
		return e
	}
	fmt.Println("STATIC PASS: файлы проверены; EXE и сохранения не затронуты.")
	fmt.Println("Резервная копия:", backup)
	return nil
}
func main() {
	initConsole()
	mode := flag.String("mode", "", "install, check, test, restore")
	game := flag.String("game", "", "папка Yakuza 3")
	backup := flag.String("backup", "", "папка резервной копии вне игры")
	payload := flag.String("payload", "", "отдельный точный архив (сборка/тест)")
	flag.Parse()
	interactive := *mode == ""
	in := bufio.NewReader(os.Stdin)
	if interactive {
		fmt.Println("Русификатор Yui — Yakuza 3 Remastered. Обновление RC4 до RC5.")
		fmt.Print("Режим [install/check/test/restore, по умолчанию check]: ")
		s, _ := in.ReadString('\n')
		*mode = strings.TrimSpace(s)
		if *mode == "" {
			*mode = "check"
		}
	}
	if *game == "" {
		*game = detectGame()
		fmt.Printf("Путь к папке с Yakuza3.exe [%s]: ", *game)
		s, _ := in.ReadString('\n')
		if strings.TrimSpace(s) != "" {
			*game = strings.Trim(strings.TrimSpace(s), "\"")
		}
	}
	if *game == "" {
		fmt.Fprintln(os.Stderr, "Путь не указан")
		os.Exit(2)
	}
	if *backup == "" {
		*backup = filepath.Join(filepath.Dir(*game), "Yakuza3-Yui-RC5-Upgrade-Backup")
	}
	exe, e := os.Executable()
	if e == nil {
		var p *Package
		p, e = openPackage(exe, *payload)
		if e == nil {
			defer p.Handle.Close()
			e = execute(p, *game, *backup, *mode)
		}
	}
	code := 0
	if e != nil {
		fmt.Fprintln(os.Stderr, "BLOCKED:", e)
		code = 2
	}
	if interactive && runtime.GOOS == "windows" {
		fmt.Print("Нажмите Enter для выхода.")
		in.ReadString('\n')
	}
	os.Exit(code)
}

var _ = time.Now
