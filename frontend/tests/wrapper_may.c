/* A wrapper that frees only sometimes gives a tier 2 pair. */
#include <stdlib.h>

struct object {
  int refcount;
  int value;
};

static void unref(struct object *o) {
  if (--o->refcount == 0)
    free(o); /* free a */
}

int wrapper_may(struct object *o) {
  unref(o);
  return o->value; /* use a tier 2 */
}
