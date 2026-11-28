/* The callee reaches the freed pointer through the address of a local.
   Juliet flow variants 63 and 64 have this shape. */
#include <stdlib.h>

static char sink(char **slot) {
  char *p = *slot;
  return p[0]; /* use a tier 2 */
}

char pointer_to_pointer(void) {
  char *data = malloc(8);
  if (!data)
    return 0;
  data[0] = 'a';
  free(data); /* free a */
  return sink(&data);
}
