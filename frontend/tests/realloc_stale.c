/* realloc may move the block. A pointer kept from before is then stale.
   This is only reported when realloc is treated as a free. */
#include <stdlib.h>

char realloc_stale(char *old, size_t size) {
  char *grown = realloc(old, size); /* free a */
  if (!grown)
    return 0;
  return old[0]; /* use a tier 2 only --realloc */
}
