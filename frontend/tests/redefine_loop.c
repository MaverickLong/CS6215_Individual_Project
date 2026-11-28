/* Each iteration frees a new object. The value of the previous iteration is
   gone, so there is no pair. */
#include <stdlib.h>

int *next(void);

int redefine_loop(int n) {
  int sum = 0;
  for (int i = 0; i < n; i++) {
    int *p = next();
    sum += *p; /* use a tier 1 only --no-redefine */
    free(p);   /* free a */ /* use a tier 1 only --no-redefine */
  }
  return sum;
}
