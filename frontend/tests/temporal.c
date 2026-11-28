/* A use before the free is not a pair. */
#include <stdlib.h>

int temporal(int *p) {
  int value = *p; /* use a tier 1 only --no-temporal */
  free(p);        /* free a */
  return value;
}
