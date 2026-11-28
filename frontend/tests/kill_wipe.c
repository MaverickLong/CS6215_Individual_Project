/* Clearing the whole struct overwrites every field. */
#include <stdlib.h>
#include <string.h>

struct buffer {
  int size;
  char *data;
};

char kill_wipe(struct buffer *b) {
  free(b->data); /* free a */
  memset(b, 0, sizeof(*b));
  return b->data[0]; /* use a tier 2 only --no-kill */
}
