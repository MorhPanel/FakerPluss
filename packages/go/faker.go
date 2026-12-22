package faker_plus

import (
	"fmt"
	"math/rand/v2"
	"os"
	"strings"
)

type Locale string
type Gender int

const (
	Any Gender = iota
	Male
	Female
	Unisex
)

type Stats struct {
	Male, Female, Unisex, First, Last int
}

type row [4][]string

type Faker struct {
	data  map[Locale]row
	codes []Locale
}

func New() *Faker {
	f, err := parse(lite)
	if err != nil {
		panic(err)
	}
	return f
}

func Load(path string) (*Faker, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	return parse(string(data))
}

func parse(text string) (*Faker, error) {
	f := &Faker{data: make(map[Locale]row)}
	for _, line := range strings.Split(strings.TrimSuffix(text, "\n"), "\n") {
		fields := strings.Split(strings.TrimSuffix(line, "\r"), "\t")
		code := Locale(fields[0])
		_, exists := f.data[code]
		if len(fields) != 5 || len(code) != 2 || exists || fields[4] == "" {
			return nil, fmt.Errorf("malformed locale %q", code)
		}
		var r row
		for i, field := range fields[1:] {
			if field != "" {
				r[i] = strings.Split(field, "|")
			}
		}
		if r.size(Any) == 0 {
			return nil, fmt.Errorf("missing first names for %s", code)
		}
		f.data[code] = r
		f.codes = append(f.codes, code)
	}
	return f, nil
}

func (f *Faker) Locales() []Locale {
	return append([]Locale(nil), f.codes...)
}

func (r *row) size(g Gender) int {
	if g == Any {
		return len(r[0]) + len(r[1]) + len(r[2])
	}
	return len(r[g-1])
}

func (f *Faker) candidates(code Locale) []Locale {
	if code == MIXED {
		return f.codes
	}
	return []Locale{code}
}

func (f *Faker) Stats(code Locale) (Stats, error) {
	var s Stats
	for _, c := range f.candidates(code) {
		r, ok := f.data[c]
		if !ok {
			return Stats{}, fmt.Errorf("unknown locale %q", c)
		}
		s.Male += len(r[0])
		s.Female += len(r[1])
		s.Unisex += len(r[2])
		s.Last += len(r[3])
	}
	s.First = s.Male + s.Female + s.Unisex
	return s, nil
}

type draw func(int) int

func (f *Faker) choose(code Locale, g Gender, next draw) (row, error) {
	if g < Any || g > Unisex {
		return row{}, fmt.Errorf("invalid gender %d", g)
	}
	var eligible []Locale
	for _, c := range f.candidates(code) {
		r, ok := f.data[c]
		if ok && r.size(g) > 0 {
			eligible = append(eligible, c)
		}
	}
	if len(eligible) == 0 {
		return row{}, fmt.Errorf("no matching names in %s", code)
	}
	return f.data[eligible[next(len(eligible))]], nil
}

func render(name string, ascii bool) string {
	native, folded, ok := strings.Cut(name, "~")
	if ascii && ok {
		return folded
	}
	return native
}

func (r *row) first(g Gender, ascii bool, next draw) string {
	i := next(r.size(g))
	if g != Any {
		return render(r[g-1][i], ascii)
	}
	group := 0
	for i >= len(r[group]) {
		i -= len(r[group])
		group++
	}
	return render(r[group][i], ascii)
}

func (r *row) last(ascii bool, next draw) string {
	return render(r[3][next(len(r[3]))], ascii)
}

func (f *Faker) FirstName(code Locale, g Gender, ascii bool) (string, error) {
	r, err := f.choose(code, g, rand.IntN)
	if err != nil {
		return "", err
	}
	return r.first(g, ascii, rand.IntN), nil
}

func (f *Faker) LastName(code Locale, ascii bool) (string, error) {
	r, err := f.choose(code, Any, rand.IntN)
	if err != nil {
		return "", err
	}
	return r.last(ascii, rand.IntN), nil
}

func (f *Faker) FullName(code Locale, g Gender, ascii bool) (string, error) {
	r, err := f.choose(code, g, rand.IntN)
	if err != nil {
		return "", err
	}
	return r.first(g, ascii, rand.IntN) + " " + r.last(ascii, rand.IntN), nil
}
