/* A helper returns a pointer it has freed. */
#include <stdlib.h>

static char *make(int n) {
  char *p = malloc(n);
  if (p)
    free(p); /* free a */
  return p;
}

char returns_freed(void) {
  char *p = make(8);
  return p[0]; /* use a tier 1 */
}
