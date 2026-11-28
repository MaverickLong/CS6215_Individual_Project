/* A callee that always overwrites the field ends the pair as well. */
#include <stdlib.h>

struct buffer {
  char *data;
};

static void destroy(struct buffer *b) {
  free(b->data); /* free a */
}

static void init(struct buffer *b) {
  b->data = calloc(1, 16);
}

char kill_callee(struct buffer *b) {
  destroy(b);
  init(b);
  return b->data[0]; /* use a tier 2 only --no-kill */
}
