// Builds nothing useful: it imports the standard packages contest solutions use, so that compiling this file once at image
// build time leaves them in the build cache (see Dockerfile).
package main

import (
	"bufio"
	"bytes"
	"container/heap"
	"container/list"
	"container/ring"
	"errors"
	"fmt"
	"io"
	"maps"
	"math"
	"math/big"
	"math/bits"
	"math/rand"
	"os"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode"
	"unicode/utf8"
)

type intHeap []int

func (h intHeap) Len() int           { return len(h) }
func (h intHeap) Less(i, j int) bool { return h[i] < h[j] }
func (h intHeap) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *intHeap) Push(x any)        { *h = append(*h, x.(int)) }
func (h *intHeap) Pop() any {
	old := *h
	n := len(old)
	x := old[n-1]
	*h = old[:n-1]
	return x
}

func main() {
	in := bufio.NewReader(os.Stdin)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	var n int
	fmt.Fscan(in, &n)
	a := make([]int, n)
	for i := range a {
		fmt.Fscan(in, &a[i])
	}
	sort.Ints(a)
	slices.Sort(a)
	h := &intHeap{}
	heap.Init(h)
	l := list.New()
	r := ring.New(1)
	m := map[string]int{}
	m["a"] = len(maps.Clone(m))
	var mu sync.Mutex
	mu.Lock()
	m["b"]++
	mu.Unlock()
	var buf bytes.Buffer
	buf.WriteString(strings.ToUpper(strconv.Itoa(bits.Len(uint(n)))))
	fmt.Fprintln(out, math.Sqrt(2), big.NewInt(1), rand.Intn(2), l.Len(), r.Len(), time.Now().Year(), unicode.IsDigit('1'),
		utf8.RuneCountInString("x"), errors.New("e"), io.EOF, buf.String())
}
