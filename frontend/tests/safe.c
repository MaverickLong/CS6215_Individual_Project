/* Correct code: no pair is expected. */
#include <stdlib.h>
#include <string.h>

struct buffer {
  char *data;
};

static void reset(struct buffer *b) {
  free(b->data);
  b->data = NULL;
}

size_t safe(struct buffer *b, const char *text) {
  size_t length = strlen(text);
  reset(b);
  b->data = malloc(length + 1);
  if (b->data)
    memcpy(b->data, text, length + 1);
  return length;
}
