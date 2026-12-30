#ifndef HH_POCSAG_INBOX_H
#define HH_POCSAG_INBOX_H

#include <stdint.h>
#include <stdbool.h>

#define HH_INBOX_SIZE 32
#define HH_INBOX_TEXT_MAX 143

typedef struct {
    uint32_t id;
    uint32_t cap;
    uint32_t received_ms;
    uint8_t function;
    bool unread;
    bool truncated;
    char text[HH_INBOX_TEXT_MAX + 1];
} hh_page_t;

void hh_inbox_add(uint32_t cap,
                  unsigned function,
                  const char *text,
                  uint32_t received_ms,
                  bool truncated);

uint16_t hh_inbox_count(void);
uint16_t hh_inbox_unread(void);
bool hh_inbox_get(uint16_t index, hh_page_t *out);
bool hh_inbox_read(uint32_t id);
bool hh_inbox_delete(uint32_t id);
void hh_inbox_clear(void);
void hh_inbox_set_lock(void (*lock)(void),
                       void (*unlock)(void));
bool hh_inbox_get_id(uint32_t id, hh_page_t *out);

bool hh_clock_page_sync(uint32_t cap,const char *text,bool personal,uint32_t now);
uint32_t hh_clock_page_sample(uint32_t *secs,uint32_t *stamp);

#endif
