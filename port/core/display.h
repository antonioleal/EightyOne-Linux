/* EightyOne Linux port - display rendering (replaces AccDraw_.h).
 * GPL v2 or later. */
#ifndef EO_DISPLAY_H
#define EO_DISPLAY_H

#include "zx81config.h"

extern DWORD Palette[256];     // 0x00BBGGRR, set by TArtifacts::TrackBarChange
// Sets up the frame buffer and the visible window for the machine, border
// size and TV effects (call after any of them changes).  'resize' is unused.
void AccurateInit(int resize);
// A frame is complete: hands the visible window to IHost::FrameReady
// (every frameskip+1 frames, or always when single-stepping).
void AccurateUpdateDisplay(bool singlestep);
// Rasterises one emulated scan line into the frame buffer, following the
// machine's sync pulses (beam position, frame flyback).  Returns 0.
int AccurateDraw(SCANLINE *Line);
// Fills the rest of the frame (from the beam position) with colour 0.
void CompleteFrame(void);
// Palette[] (BGR) -> the 0x00RRGGBB colours the host gets.
void RecalcPalette(void);
// Nothing: the host scales the picture itself.
void RecalcWinSize(void);
// Upstream's renderer start/stop/border hooks: nothing to do here.
int RenderInit(void);
void RenderEnd(void);
void RenderDrawBorder(void);
// AccDraw_.cpp SaveScreenShot: the visible picture as a 24-bit .bmp.
bool SaveScreenShot(const char* fileName);

// The visible window in the frame buffer (pixels; right/bottom exclusive).
extern int WinL, WinR, WinT, WinB;

#endif
