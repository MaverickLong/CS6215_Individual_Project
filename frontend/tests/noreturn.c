/* A free followed by a function that never returns is not followed by the
   use. The redis example of the paper has this shape. */
#include <stdlib.h>

static void die(void) {
  exit(1);
}

static void fail(void) {
  die();
}

int noreturn(int *p, int bad) {
  if (bad) {
    free(p); /* free a */
    fail();
  }
  return *p; /* use a tier 1 only --no-noreturn */
}
