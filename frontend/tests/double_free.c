/* A second free of the same value is reported as a use of kind free. */
#include <stdlib.h>

void double_free(char *p, int again) {
  free(p); /* free a */
  if (again)
    free(p); /* use a tier 1 */
}
