// This inert process ignores all arguments and emits one synthetic observation.
package main

import (
	"fmt"
	"os"
	"time"
)

func main() {
	time.Sleep(10 * time.Second)
	fmt.Fprintln(os.Stderr, "#42 DONE cov: 7 ft: 9 corp: 1/4b exec/s: 2 rss: 4Mb")
}
