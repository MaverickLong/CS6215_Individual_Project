/* A cursor starts at the head of a list and is freed. The head still points
   to the freed node. This is only reported with the cursors extension. */
#include <stdlib.h>

struct node {
  struct node *next;
  int value;
};

struct list {
  struct node *head;
};

int freed_cursor(struct list *l) {
  struct node *n = l->head;
  while (n && n->value < 0)
    n = n->next;
  if (!n)
    return 0;
  free(n);               /* free a */
  return l->head->value; /* use a tier 2 only --cursors */
}
