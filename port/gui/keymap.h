/* EightyOne Linux port - wxWidgets key events -> Windows VK codes.
 * GPL v2 or later. */
#ifndef EO_GUI_KEYMAP_H
#define EO_GUI_KEYMAP_H

#include <wx/event.h>

// The VK code for a key event, or 0 if the emulator has no use for it
// (function keys are left to the menus).
int WxKeyToVK(const wxKeyEvent& event);

#endif
