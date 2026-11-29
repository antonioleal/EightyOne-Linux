/* EightyOne Linux port - the <winioctl.h> declarations used by ide/ide.cpp.
 * Physical-drive pass-through is not supported on Linux: DeviceIoControl()
 * always fails, and CreateFile() on "\\.\PhysicalDriveN" paths fails too, so
 * no physical drives are ever detected.  HDF/VHD images work normally.
 * GPL v2 or later. */
#ifndef EO_COMPAT_WINIOCTL_H
#define EO_COMPAT_WINIOCTL_H
#include "windows.h"

typedef union { struct { DWORD LowPart; LONG HighPart; } u; int64_t QuadPart; } LARGE_INTEGER;
typedef enum { Unknown, RemovableMedia = 11, FixedMedia = 12 } MEDIA_TYPE;
typedef struct
{
        LARGE_INTEGER Cylinders;
        MEDIA_TYPE MediaType;
        DWORD TracksPerCylinder;
        DWORD SectorsPerTrack;
        DWORD BytesPerSector;
} DISK_GEOMETRY;
typedef struct
{
        LARGE_INTEGER StartingOffset;
        LARGE_INTEGER PartitionLength;
        DWORD HiddenSectors;
        DWORD PartitionNumber;
        BYTE PartitionType;
        BOOL BootIndicator;
        BOOL RecognizedPartition;
        BOOL RewritePartition;
} PARTITION_INFORMATION;

#define IOCTL_DISK_GET_DRIVE_GEOMETRY 0x00070000
#define IOCTL_DISK_GET_PARTITION_INFO 0x00074004

/* Always fails (FALSE): no physical-drive pass-through on Linux. */
static inline BOOL DeviceIoControl(HANDLE h, DWORD code, void* in, DWORD inLen,
                                   void* out, DWORD outLen, DWORD* returned, LPOVERLAPPED ov)
{
        (void)h; (void)code; (void)in; (void)inLen; (void)out; (void)outLen; (void)returned; (void)ov;
        return FALSE;
}
#endif
