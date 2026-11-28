/* The free and the uses are in the same function but in different calls of
   it. The sed bug of the paper has this shape. */
#include <stdlib.h>

struct context {
  int *entries;
  int count;
  int capacity;
};

static int add_entry(struct context *c, int value) {
  if (c->count >= c->capacity) {
    int *grown = realloc(c->entries, 2 * c->capacity * sizeof(int)); /* use a tier 2 */
    if (grown == NULL) {
      free(c->entries); /* free a */ /* use a tier 2 */
      return -1;
    }
    c->entries = grown;
    c->capacity *= 2;
  }
  c->entries[c->count++] = value; /* use a tier 2 */
  return 0;
}

int reentry_loop(struct context *c, int n) {
  int failures = 0;
  for (int i = 0; i < n; i++)
    if (add_entry(c, i) < 0)
      failures++;
  return failures;
}
