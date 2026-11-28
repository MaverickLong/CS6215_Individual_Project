/* The freed pointer was stored in a field before. Loading the field gives
   the dangling pointer. */
#include <stdlib.h>

struct holder {
  char *data;
};

char store_alias(struct holder *h) {
  char *p = malloc(8);
  if (!p)
    return 0;
  h->data = p;
  free(p);           /* free a */
  return h->data[0]; /* use a tier 2 */
}
