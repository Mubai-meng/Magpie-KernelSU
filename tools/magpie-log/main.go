// magpie-log: 把 magpie 内核（Go，在 Android 上 time.Local 恒为 UTC）写到 stdout/stderr 的
// 行首时间戳 “YYYY/MM/DD HH:MM:SS” 由 UTC 换算为本机时区后原样输出，其余内容逐字节透传。
//
// 用法（由 magpie-ctl 启动）：magpie web ... 2>&1 | magpie-log >> magpie.log
// 时区：MAGPIE_LOG_TZ（IANA 名称，如 Asia/Shanghai；内嵌 tzdata），否则 MAGPIE_LOG_OFFSET（如 +0800），否则 UTC。
// 启动时在输出开头写一行 "# magpie-log:" 标记，供模块 WebUI 判断日志是否已经本地化，避免重复换算。
package main

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"
	"time"
	_ "time/tzdata"
)

const (
	layout   = "2006/01/02 15:04:05"
	markerAt = "# magpie-log:"
)

func isDigit(b byte) bool { return b >= '0' && b <= '9' }

func stampLike(b []byte) bool {
	if len(b) < 19 {
		return false
	}
	if b[4] != '/' || b[7] != '/' || b[10] != ' ' || b[13] != ':' || b[16] != ':' {
		return false
	}
	for _, i := range []int{0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18} {
		if !isDigit(b[i]) {
			return false
		}
	}
	if len(b) > 19 && b[19] != ' ' && b[19] != '\t' && b[19] != '\r' && b[19] != '\n' {
		return false
	}
	return true
}

func fixedZone(off string) (*time.Location, error) {
	off = strings.TrimSpace(off)
	if off == "" {
		return nil, errors.New("empty offset")
	}
	sign := 1
	switch off[0] {
	case '+':
		off = off[1:]
	case '-':
		sign = -1
		off = off[1:]
	case 'z', 'Z':
		return time.UTC, nil
	default:
		return nil, errors.New("bad offset")
	}
	off = strings.ReplaceAll(off, ":", "")
	if len(off) == 2 {
		off += "00"
	}
	if len(off) != 4 {
		return nil, errors.New("bad offset")
	}
	h, err1 := strconv.Atoi(off[:2])
	m, err2 := strconv.Atoi(off[2:])
	if err1 != nil || err2 != nil || h > 14 || m > 59 {
		return nil, errors.New("bad offset")
	}
	return time.FixedZone(fmt.Sprintf("UTC%+03d:%02d", sign*h, m), sign*(h*3600+m*60)), nil
}

func pickLocation() *time.Location {
	tz := strings.TrimSpace(os.Getenv("MAGPIE_LOG_TZ"))
	if tz == "" {
		tz = strings.TrimSpace(os.Getenv("TZ"))
	}
	if tz != "" && tz != "UTC" && tz != "Local" {
		if l, err := time.LoadLocation(tz); err == nil {
			return l
		}
	}
	if l, err := fixedZone(os.Getenv("MAGPIE_LOG_OFFSET")); err == nil {
		return l
	}
	return time.UTC
}

func convert(line []byte, loc *time.Location) []byte {
	if !stampLike(line) {
		return line
	}
	t, err := time.Parse(layout, string(line[:19]))
	if err != nil {
		return line
	}
	local := t.In(loc).Format(layout)
	out := make([]byte, 0, len(line)+8)
	out = append(out, local...)
	out = append(out, line[19:]...)
	return out
}

func run(stdin io.Reader, stdout io.Writer, loc *time.Location) error {
	r := bufio.NewReaderSize(stdin, 64*1024)
	for {
		line, err := r.ReadBytes('\n')
		if len(line) > 0 {
			if _, werr := stdout.Write(convert(line, loc)); werr != nil {
				return werr
			}
		}
		if err != nil {
			if err == io.EOF {
				return nil
			}
			return err
		}
	}
}

func main() {
	loc := pickLocation()
	if len(os.Args) > 1 && os.Args[1] == "--selftest" {
		fmt.Fprintf(os.Stdout, "%s selftest ok zone=%s\n", markerAt, loc.String())
		return
	}
	zone := loc.String()
	if zone == "" || zone == "UTC" {
		zone = "UTC"
	}
	fmt.Fprintf(os.Stdout, "%s 行首时间已换算为本机时区（%s）\n", markerAt, zone)
	if err := run(os.Stdin, os.Stdout, loc); err != nil {
		fmt.Fprintf(os.Stderr, "magpie-log: %v\n", err)
		os.Exit(0)
	}
}
