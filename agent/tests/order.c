/* Facts for the witness check: a call, a loop, and a use before the free. */
#include <stdlib.h>

void sink(char *p) { p[0] = 0; }

void order(int n) {
  char *p = malloc(8);
  p[0] = 1;
  free(p);
  sink(p);
  for (int i = 0; i < n; i++) {
    p[1] = 2;
    p[2] = 3;
  }
}
