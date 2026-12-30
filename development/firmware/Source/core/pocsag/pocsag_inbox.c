#include "pocsag_inbox.h"
#include <string.h>

static hh_page_t inbox[HH_INBOX_SIZE] __attribute__((section(".hh_pager"), aligned(4)));
static uint16_t count;
static uint32_t serial;
static void (*lock_fn)(void);
static void (*unlock_fn)(void);

void hh_inbox_set_lock(void (*l)(void),
                       void (*u)(void))
{
    lock_fn = l;
    unlock_fn = u;
}

static void inbox_lock(void)
{
    if (lock_fn)
        lock_fn();
}

static void inbox_unlock(void)
{
    if (unlock_fn)
        unlock_fn();
}

static void inbox_add_internal(uint32_t cap,
                  unsigned function,
                  const char *text,
                  uint32_t received_ms,
                  bool truncated)
{
    if (!text)
        return;

    if (count < HH_INBOX_SIZE)
        count++;

    memmove(&inbox[1], &inbox[0],
            (count - 1) * sizeof(inbox[0]));

    hh_page_t *m = &inbox[0];

    memset(m, 0, sizeof(*m));

    if (++serial == 0)
        ++serial;

    m->id = serial;
    m->cap = cap;
    m->function = function & 3u;
    m->received_ms = received_ms;
    m->unread = true;
    m->truncated = truncated ||
                   strlen(text) > HH_INBOX_TEXT_MAX;

    strncpy(m->text, text, HH_INBOX_TEXT_MAX);
    m->text[HH_INBOX_TEXT_MAX] = 0;
}

static uint16_t inbox_count_internal(void)
{
    return count;
}

static uint16_t inbox_unread_internal(void)
{
    uint16_t n = 0;

    for (uint16_t i = 0; i < count; i++)
        if (inbox[i].unread)
            n++;

    return n;
}

static bool inbox_get_internal(uint16_t index, hh_page_t *out)
{
    if (!out || index >= count)
        return false;

    *out = inbox[index];
    return true;
}

static bool inbox_read_internal(uint32_t id)
{
    for (uint16_t i = 0; i < count; i++) {
        if (inbox[i].id == id) {
            inbox[i].unread = false;
            return true;
        }
    }

    return false;
}

static bool inbox_delete_internal(uint32_t id)
{
    for (uint16_t i = 0; i < count; i++) {
        if (inbox[i].id == id) {
            memmove(&inbox[i], &inbox[i + 1],
                    (count - i - 1) * sizeof(inbox[0]));

            count--;
            memset(&inbox[count], 0, sizeof(inbox[0]));
            return true;
        }
    }

    return false;
}

static void inbox_clear_internal(void)
{
    memset(inbox, 0, sizeof(inbox));
    count = 0;
}

void hh_inbox_add(uint32_t cap, unsigned function, const char *text, uint32_t received_ms, bool truncated)
{
    inbox_lock();
    inbox_add_internal(cap, function, text, received_ms, truncated);
    inbox_unlock();
}

uint16_t hh_inbox_count(void)
{
    inbox_lock();
    uint16_t result = inbox_count_internal();
    inbox_unlock();
    return result;
}

uint16_t hh_inbox_unread(void)
{
    inbox_lock();
    uint16_t result = inbox_unread_internal();
    inbox_unlock();
    return result;
}

bool hh_inbox_get(uint16_t index, hh_page_t *out)
{
    inbox_lock();
    bool result = inbox_get_internal(index, out);
    inbox_unlock();
    return result;
}

bool hh_inbox_read(uint32_t id)
{
    inbox_lock();
    bool result = inbox_read_internal(id);
    inbox_unlock();
    return result;
}

bool hh_inbox_delete(uint32_t id)
{
    inbox_lock();
    bool result = inbox_delete_internal(id);
    inbox_unlock();
    return result;
}

void hh_inbox_clear(void)
{
    inbox_lock();
    inbox_clear_internal();
    inbox_unlock();
}

bool hh_inbox_get_id(uint32_t id, hh_page_t *out)
{
    bool found = false;

    if (!out)
        return false;

    inbox_lock();

    for (uint16_t i = 0; i < count; i++) {
        if (inbox[i].id == id) {
            *out = inbox[i];
            found = true;
            break;
        }
    }

    inbox_unlock();
    return found;
}

/* DAPNET UTC time messages, not inbox messages. The CET and other timezone RICs
 * are deliberately not accepted. Time is advisory and unauthenticated. */
static uint32_t hh_clock_secs, hh_clock_stamp, hh_clock_serial;
static int hh_pair(const char *s)
{
    if (s[0]<'0'||s[0]>'9'||s[1]<'0'||s[1]>'9') return -1;
    return (s[0]-'0')*10+s[1]-'0';
}
static bool hh_date_ok(int yy,int mm,int dd)
{
    static const uint8_t days[]={31,28,31,30,31,30,31,31,30,31,30,31};
    return yy>=0 && mm>=1 && mm<=12 && dd>=1 &&
        dd<=days[mm-1]+(mm==2 && yy%4==0);
}
bool hh_clock_page_sync(uint32_t cap,const char *text,bool personal,uint32_t now)
{
    if (!text) return false;
    size_t n=strlen(text);
    int h=-1,m=-1,s=-1;
    if (cap==216 && n==26 && !memcmp(text,"YYYYMMDDHHMMSS",14)) {
        if (!hh_date_ok(hh_pair(text+14),hh_pair(text+16),hh_pair(text+18))) return false;
        h=hh_pair(text+20);m=hh_pair(text+22);s=hh_pair(text+24);
    } else if (cap==200 && (n==16 || n==32) && !memcmp(text,"XTIME=",6)) {
        if (n==32 && memcmp(text,text+16,16)) return false;
        if (!hh_date_ok(hh_pair(text+14),hh_pair(text+12),hh_pair(text+10))) return false;
        h=hh_pair(text+6);m=hh_pair(text+8);s=0;
    } else if (personal && n==15 && !memcmp(text,"HHCLK ",6) &&
               text[8]==':' && text[11]==':' && text[14]=='Z') {
        h=hh_pair(text+6);m=hh_pair(text+9);s=hh_pair(text+12);
    }
    if (h<0||h>23||m<0||m>59||s<0||s>59) return false;
    inbox_lock();
    hh_clock_secs=(uint32_t)(h*3600+m*60+s);
    hh_clock_stamp=now;
    if (++hh_clock_serial==0) ++hh_clock_serial;
    inbox_unlock();
    return true;
}
uint32_t hh_clock_page_sample(uint32_t *secs,uint32_t *stamp)
{
    inbox_lock();
    *secs=hh_clock_secs;*stamp=hh_clock_stamp;
    uint32_t seq=hh_clock_serial;
    inbox_unlock();
    return seq;
}
