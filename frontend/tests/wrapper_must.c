/* A wrapper that always frees its argument is a free site itself. */
#include <stdlib.h>

static void release(int *p) {
  if (p == NULL)
    return;
  free(p);
}

int wrapper_must(int *p) {
  release(p); /* free a */
  return *p;  /* use a tier 1 */
}
