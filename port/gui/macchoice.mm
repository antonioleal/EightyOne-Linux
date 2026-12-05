/* EightyOne macOS port - the tick in a drop-down list's menu.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include "macchoice.h"

#include <wx/choice.h>
#import <Cocoa/Cocoa.h>

void SyncChoiceTicks(wxChoice* choice)
{
        NSPopUpButton* button = (NSPopUpButton*)choice->GetHandle();
        if (![button isKindOfClass:[NSPopUpButton class]]) return;
        NSMenuItem* selected = [button selectedItem];
        for (NSMenuItem* item in [[button menu] itemArray])
        {
                NSControlStateValue state = item == selected ? NSControlStateValueOn : NSControlStateValueOff;
                if ([item state] != state) [item setState:state];
        }
}
