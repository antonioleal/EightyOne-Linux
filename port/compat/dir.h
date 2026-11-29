/* EightyOne Linux port - Borland <dir.h> subset. GPL v2 or later. */
#ifndef EO_COMPAT_DIR_H
#define EO_COMPAT_DIR_H
#include <unistd.h>
#include <sys/stat.h>
#include "windows.h"
#ifndef MAXPATH
#define MAXPATH MAX_PATH
#endif
#ifdef __cplusplus
/* Borland's single-argument mkdir(). */
static inline int mkdir(const char* path) { return ::mkdir(path, 0755); }
#endif
#endif
