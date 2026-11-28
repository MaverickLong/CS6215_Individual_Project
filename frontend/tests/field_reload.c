/* The pointer is loaded from a field again after the free. */
#include <stdlib.h>

struct buffer {
  char *data;
};

char field_reload(struct buffer *b) {
  free(b->data);     /* free a */
  return b->data[0]; /* use a tier 2 */
}
