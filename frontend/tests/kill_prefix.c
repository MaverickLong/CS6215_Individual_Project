/* Re-pointing an intermediate pointer ends the pair: after the list head
   moves on, head->name is a different object. */
#include <stdlib.h>

struct label {
  struct label *next;
  char *name;
};

static struct label *head;

static struct label *release(struct label *l) {
  struct label *next = l->next;
  free(l->name); /* free a */ /* use a tier 2 only --no-kill */
  return next;
}

void kill_prefix(void) {
  while (head)
    head = release(head);
}
