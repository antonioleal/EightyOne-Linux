/* EightyOne Linux port - wxWidgets key events -> Windows virtual-key codes.
 *
 * The emulator's keyboard mapping (kbstatus.cpp) works with Windows VK
 * codes on a US layout: letters, digits and the punctuation keys by
 * position.  Shifted punctuation is mapped back to its key so that the
 * key-up of a key pressed with Shift matches its key-down.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include "keymap.h"
#include "vkcodes.h"

#ifdef __WXOSX__
// macOS virtual key codes (Carbon's kVK_...) for telling left and right
// modifiers apart (wxOSX reports them as the raw key code).  On a Mac,
// wx calls the Command key WXK_CONTROL and the Control key
// WXK_RAW_CONTROL: Control is the emulator's Ctrl, Option its Alt, and
// Command is left to the menu shortcuts.
enum
{
        MAC_Shift_R = 0x3c, MAC_Control_R = 0x3e, MAC_Option_R = 0x3d
};
#else
// X11 keysyms for telling left and right modifiers apart (wxGTK reports
// the keysym as the raw key code).
enum
{
        XK_Shift_L = 0xffe1, XK_Shift_R = 0xffe2,
        XK_Control_L = 0xffe3, XK_Control_R = 0xffe4,
        XK_Alt_L = 0xffe9, XK_Alt_R = 0xffea,
        XK_ISO_Level3_Shift = 0xfe03                    // AltGr
};
#endif

// A punctuation character -> the VK code of its key on a US keyboard
// (shifted symbols -> their unshifted key); 0 if unknown.
static int Punctuation(int c)
{
        switch (c)
        {
        case ';': case ':':  return VK_OEM_1;
        case '=': case '+':  return VK_OEM_PLUS;
        case ',': case '<':  return VK_OEM_COMMA;
        case '-': case '_':  return VK_OEM_MINUS;
        case '.': case '>':  return VK_OEM_PERIOD;
        case '/': case '?':  return VK_OEM_2;
        case '`': case '~':  return VK_OEM_3;
        case '[': case '{':  return VK_OEM_4;
        case '\\': case '|': return VK_OEM_5;
        case ']': case '}':  return VK_OEM_6;
        case '\'': case '"': return VK_OEM_7;
        // shifted digits (US layout)
        case '!': return '1';
        case '@': return '2';
        case '#': return '3';
        case '$': return '4';
        case '%': return '5';
        case '^': return '6';
        case '&': return '7';
        case '*': return '8';
        case '(': return '9';
        case ')': return '0';
        }
        return 0;
}

int WxKeyToVK(const wxKeyEvent& event)
{
        int code = event.GetKeyCode();
        unsigned raw = event.GetRawKeyCode();

        if (code >= 'A' && code <= 'Z') return code;
        if (code >= 'a' && code <= 'z') return code - 'a' + 'A';
        if (code >= '0' && code <= '9') return code;

        switch (code)
        {
#ifdef __WXOSX__
        case WXK_SHIFT:   return raw == MAC_Shift_R ? VK_RSHIFT : VK_LSHIFT;
        case WXK_RAW_CONTROL: return raw == MAC_Control_R ? VK_RCONTROL : VK_LCONTROL;
        case WXK_ALT:     return raw == MAC_Option_R ? VK_RMENU : VK_LMENU;
        case WXK_CONTROL: return 0;             // Command: the menus'
#else
        case WXK_SHIFT:   return raw == XK_Shift_R ? VK_RSHIFT : VK_LSHIFT;
        case WXK_CONTROL: return raw == XK_Control_R ? VK_RCONTROL : VK_LCONTROL;
        case WXK_ALT:     return (raw == XK_Alt_R || raw == XK_ISO_Level3_Shift) ? VK_RMENU : VK_LMENU;
#endif
        case WXK_SPACE:   return VK_SPACE;
        case WXK_RETURN:
        case WXK_NUMPAD_ENTER: return VK_RETURN;
        case WXK_BACK:    return VK_BACK;
        case WXK_TAB:     return VK_TAB;
        case WXK_ESCAPE:  return VK_ESCAPE;
        case WXK_DELETE:  return VK_DELETE;
        case WXK_INSERT:  return VK_INSERT;
        case WXK_HOME:    return VK_HOME;
        case WXK_END:     return VK_END;
        case WXK_PAGEUP:  return VK_PRIOR;
        case WXK_PAGEDOWN: return VK_NEXT;
        case WXK_LEFT:    return VK_LEFT;
        case WXK_RIGHT:   return VK_RIGHT;
        case WXK_UP:      return VK_UP;
        case WXK_DOWN:    return VK_DOWN;
        case WXK_CAPITAL: return VK_CAPITAL;
        case WXK_NUMLOCK: return VK_NUMLOCK;
        case WXK_NUMPAD_MULTIPLY: return VK_MULTIPLY;
        case WXK_NUMPAD_ADD:      return VK_ADD;
        case WXK_NUMPAD_SUBTRACT: return VK_SUBTRACT;
        case WXK_NUMPAD_DECIMAL:  return VK_DECIMAL;
        case WXK_NUMPAD_DIVIDE:   return VK_DIVIDE;
        }

        if (code >= WXK_NUMPAD0 && code <= WXK_NUMPAD9) return VK_NUMPAD0 + (code - WXK_NUMPAD0);
        // Number-pad keys with Num Lock off: map to the digit pad too, so the
        // numeric-pad joystick works either way.
        switch (code)
        {
        case WXK_NUMPAD_INSERT:   return VK_NUMPAD0;
        case WXK_NUMPAD_END:      return VK_NUMPAD1;
        case WXK_NUMPAD_DOWN:     return VK_NUMPAD2;
        case WXK_NUMPAD_PAGEDOWN: return VK_NUMPAD3;
        case WXK_NUMPAD_LEFT:     return VK_NUMPAD4;
        case WXK_NUMPAD_BEGIN:    return VK_NUMPAD5;
        case WXK_NUMPAD_RIGHT:    return VK_NUMPAD6;
        case WXK_NUMPAD_HOME:     return VK_NUMPAD7;
        case WXK_NUMPAD_UP:       return VK_NUMPAD8;
        case WXK_NUMPAD_PAGEUP:   return VK_NUMPAD9;
        }

        if (code > 0 && code < 128) return Punctuation(code);
        return 0;
}
