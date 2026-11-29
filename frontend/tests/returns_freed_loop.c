/* A helper that returns a freed pointer is called in a loop. Every call
   frees a new object, so the free does not pair with itself. */
#include <stdlib.h>

static char *make(int n) {
  char *p = malloc(n);
  if (p)
    free(p); /* free a */ /* use a tier 1 only --no-redefine */
  return p;
}

char returns_freed_loop(int n) {
  char sum = 0;
  for (int i = 0; i < n; i++) {
    char *p = make(8);
    sum += p[0]; /* use a tier 1 */
  }
  return sum;
}
