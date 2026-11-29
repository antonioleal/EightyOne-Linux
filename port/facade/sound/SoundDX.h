/* EightyOne Linux port - replaces the DirectSound back end (sound/SoundDX.h).
 * CDSnd keeps the upstream interface; frames are handed to the IHost, which
 * plays them (SDL3 in the GUI build).  GPL v2 or later. */
#ifndef EO_FACADE_SOUNDDX_H
#define EO_FACADE_SOUNDDX_H

#include "windows.h"

class CDSnd
{
public:
        CDSnd();
        // Opens the host's audio (16-bit samples only; hWnd unused).
        // Returns 0, or -1 if the format or the host refuses.
        int Initialise(HWND hWnd, int FPS, int BitsPerSample, int SampleRate, int Channels);
        int Play();             // nothing: the host plays as frames arrive
        int End();              // closes the host's audio
        // One video frame's sound: 'len' bytes of interleaved 16-bit samples.
        void Frame(unsigned char *data, unsigned int len);

private:
        int m_BitsPerSample;
        int m_SampleRate;
        int m_Channels;
        int m_FPS;
        bool m_Open;            // the host accepted AudioOpen
};

#endif
