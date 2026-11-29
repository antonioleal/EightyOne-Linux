#ifndef LIB765CONFIG_H
#define LIB765CONFIG_H

#ifndef __linux__
#define PATH_MAX 256
#else
#include <limits.h>
#endif
#define HAVE_LIBDSK_H
#endif
