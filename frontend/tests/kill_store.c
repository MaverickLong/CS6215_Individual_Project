/* Overwriting the field after the free ends the pair. */
#include <stdlib.h>

struct buffer {
  char *data;
};

char kill_store(struct buffer *b, char *fresh) {
  free(b->data); /* free a */
  b->data = fresh;
  return b->data[0]; /* use a tier 2 only --no-kill */
}
