/* A free and a later use of the same value in one function. */
#include <stdlib.h>

int same_function(void) {
  int *p = malloc(sizeof(int));
  if (!p)
    return 0;
  *p = 1;
  free(p);   /* free a */
  return *p; /* use a tier 1 */
}
