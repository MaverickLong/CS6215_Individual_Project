/* A cursor walks an array loaded from a field. The array is freed through
   the field and the cursor is used afterwards. The gzip bug has this
   shape. */
#include <stdlib.h>

struct directive {
  int conversion;
};

struct directives {
  int count;
  struct directive *dir;
};

int phi_cursor(struct directives *d) {
  struct directive *dp = &d->dir[0];
  for (int i = 0; i < d->count; i++, dp++)
    if (dp->conversion < 0)
      break;
  free(d->dir);          /* free a */
  return dp->conversion; /* use a tier 2 */
}
