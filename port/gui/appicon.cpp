/* EightyOne Linux port - the program's icon.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include "appicon.h"

#include <wx/image.h>
#include <wx/mstream.h>
#include <wx/bitmap.h>

extern const unsigned char zx81_png[];      // port/resources/zx81.png
extern const unsigned int zx81_png_size;

const wxIconBundle& AppIcons()
{
        static wxIconBundle icons;
        if (icons.IsEmpty())
        {
                wxMemoryInputStream in(zx81_png, zx81_png_size);
                wxImage image(in, wxBITMAP_TYPE_PNG);
                if (image.IsOk())
                        for (int size : { 16, 24, 32, 48, 64, 128 })
                        {
                                wxImage scaled = image.Scale(size, size, wxIMAGE_QUALITY_HIGH);
                                wxIcon icon;
                                icon.CopyFromBitmap(wxBitmap(scaled));
                                icons.AddIcon(icon);
                        }
        }
        return icons;
}
