//go:build !windows

package main

import "os"

func isReparse(i os.FileInfo) bool { return false }
func closed() error                { return nil } // Linux fixture build only; public executable Windows.
func initConsole()                 {}
func detectGame() string           { return "" }
