/* EightyOne Linux port - the VCL's Clipbrd unit: text to the desktop's
 * clipboard through the host (IHost::SetClipboardText).  GPL v2 or later. */
#ifndef EO_COMPAT_CLIPBRD_HPP
#define EO_COMPAT_CLIPBRD_HPP
#include "vcl_model.h"
#include "host.h"

// The desktop's clipboard (VCL TClipboard), text only.
class TClipboard
{
public:
        // Puts 'text' (NULL: empty) on the clipboard; nothing without a GUI host.
        void SetTextBuf(const char* text) { if (GetHost()) GetHost()->SetClipboardText(text ? text : ""); }
};

// The VCL's global Clipboard() object.
inline TClipboard* Clipboard()
{
        static TClipboard clipboard;
        return &clipboard;
}
#endif
