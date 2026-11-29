/* EightyOne Linux port - game controllers through SDL3.
 * GPL v2 or later. */
#ifndef EO_GUI_GAMEPADS_H
#define EO_GUI_GAMEPADS_H

#include <string>
#include <vector>

struct SDL_Gamepad;
struct SDL_Joystick;

// The game controllers plugged in, published to the emulator as the
// Windows joysticks upstream reads (Joystick/Joystick.cpp, through the
// port's winmm emulation: EO_SetJoystick).  Each controller keeps its slot
// ("Game Controller N") while it stays connected.
class Gamepads
{
public:
        Gamepads();
        ~Gamepads();

        // Read the controllers (call once per frame).  Returns true when a
        // controller was plugged in or removed.
        bool Update();

        static const int Slots = 16;    // joystick ids 0..15 (as winmm)

private:
        // A controller occupying a joystick id: a gamepad (standard layout)
        // or, for a device SDL does not know, a raw joystick.
        struct Slot
        {
                unsigned id = 0;                // SDL instance id; 0 = free
                SDL_Gamepad* gamepad = nullptr;
                SDL_Joystick* joystick = nullptr;
        };
        // Opens new controllers (first free slot), closes removed ones; true if any.
        bool Detect();
        // Passes slot 'slot''s axes and buttons to EO_SetJoystick: left
        // stick (or D-pad) = X/Y, right stick = Z/R, buttons A B X Y LB RB
        // Back Start then the triggers = buttons 1..10.
        void Publish(int slot);

        bool initialised_;              // SDL's gamepad subsystem started
        int countdown_;                 // Update() calls until the next Detect()
        Slot slots_[Slots];
};

#endif
