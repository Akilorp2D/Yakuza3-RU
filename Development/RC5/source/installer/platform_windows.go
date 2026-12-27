//go:build windows

package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
)

func isReparse(i os.FileInfo) bool {
	if x, ok := i.Sys().(*syscall.Win32FileAttributeData); ok {
		return x.FileAttributes&0x400 != 0
	}
	return true
}
func closed() error {
	out, e := exec.Command("tasklist.exe", "/FI", "IMAGENAME eq Yakuza3.exe", "/FO", "CSV", "/NH").Output()
	if e != nil {
		return fmt.Errorf("Не удалось подтвердить остановку игры: %w", e)
	}
	if strings.Contains(strings.ToLower(string(out)), "yakuza3.exe") {
		return fmt.Errorf("Закройте Yakuza 3 перед установкой/восстановлением")
	}
	if len(out) == 0 {
		return fmt.Errorf("Пустой ответ tasklist")
	}
	return nil
}
func initConsole() {
	k := syscall.NewLazyDLL("kernel32.dll")
	k.NewProc("SetConsoleOutputCP").Call(65001)
	k.NewProc("SetConsoleCP").Call(65001)
}
func detectGame() string {
	cwd, _ := os.Getwd()
	cand := []string{cwd}
	for d := 'C'; d <= 'Z'; d++ {
		root := fmt.Sprintf("%c:\\", d)
		for _, rel := range []string{`SteamLibrary\steamapps\common\Yakuza 3`, `Steam\steamapps\common\Yakuza 3`, `Program Files (x86)\Steam\steamapps\common\Yakuza 3`} {
			cand = append(cand, filepath.Join(root, rel))
		}
	}
	for _, p := range cand {
		if h, e := fileHash(filepath.Join(p, "Yakuza3.exe")); e == nil && h != "" {
			return p
		}
	}
	return ""
}
