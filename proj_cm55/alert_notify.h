#ifndef ALERT_NOTIFY_H_
#define ALERT_NOTIFY_H_
#include "alert_logic.h"

#define ALERT_NOTIFY_PREFIX "ALERT "

void alert_notify_send(const alert_event_t *event);

#endif
