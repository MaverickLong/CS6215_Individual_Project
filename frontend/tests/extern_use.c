/* Passing a freed pointer to a function without a body is a tier 2 use. */
#include <stdlib.h>

void consume(char *p);

void extern_use(char *p) {
  free(p);    /* free a */
  consume(p); /* use a tier 2 except --no-externs */
}
