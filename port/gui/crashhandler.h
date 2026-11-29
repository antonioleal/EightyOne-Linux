/* EightyOne Linux port - crash reports.
 * GPL v2 or later. */
#ifndef EO_GUI_CRASHHANDLER_H
#define EO_GUI_CRASHHANDLER_H

#include <string>

// On SIGSEGV, SIGBUS, SIGFPE, SIGILL or SIGABRT, write the signal, a
// backtrace and the memory map to <configDir>/crash.log (and a note to
// stderr), then crash as usual.  Call once at start-up.
void InstallCrashHandler(const std::string& configDir);

#endif
