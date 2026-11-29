/* EightyOne Linux port - sound output through SDL3.
 * GPL v2 or later. */
#ifndef EO_GUI_AUDIO_SDL_H
#define EO_GUI_AUDIO_SDL_H

#include <stdint.h>
#include <string>

struct SDL_AudioStream;

// Plays the emulator's 16-bit sample frames on the default output device.
// Only SDL's audio subsystem is used; the window belongs to wxWidgets.
class AudioOutput
{
public:
        AudioOutput();
        ~AudioOutput();

        // (Re)open for the given format.  False if no audio device is
        // available; the emulator then runs silently.
        // In: samples per second, channels (1 or 2) and the emulated frames
        // per second (to express the queue in frames).  An open stream with
        // the same rate and channels is kept.
        bool Open(int sampleRate, int channels, int fps);
        void Close();
        bool IsOpen() const { return stream_ != nullptr; }

        // Queues 'frames' sample frames (interleaved channels) for playing.
        void Write(const int16_t* samples, int frames);

        // Audio waiting to be played, in emulated video frames.
        double QueuedFrames() const;

        void Pause(bool paused);        // stops / resumes the device (queue kept)
        void Clear();                   // drops the queued audio

        const std::string& LastError() const { return error_; }        // SDL's message from a failed Open

private:
        SDL_AudioStream* stream_;       // the device stream; NULL when closed
        int rate_, channels_, fps_;     // the open format
        bool sdlInitialised_;           // SDL's audio subsystem started (by Open)
        std::string error_;
};

#endif
