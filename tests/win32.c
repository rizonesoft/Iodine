/* Runs the site's Win32 code as it is: SNIPPET is the file, argv[1] the font. It draws one character on white. */
#define UNICODE
#include <windows.h>
#include <stdio.h>
#include <string.h>

int wmain(int count, wchar_t **words)
{
    enum { SIDE = 32 };
    if (count < 2 || !AddFontResourceExW(words[1], FR_PRIVATE, NULL)) return puts("no font"), 1;
    BITMAPINFO info = { .bmiHeader = { sizeof(BITMAPINFOHEADER), SIDE, -SIDE, 1, 32, BI_RGB } };
    DWORD *pixels = NULL;
    HDC dc = CreateCompatibleDC(NULL);
    SelectObject(dc, CreateDIBSection(dc, &info, DIB_RGB_COLORS, (void **)&pixels, NULL, 0));
    memset(pixels, 255, SIDE * SIDE * 4);
    int x = 4, y = 4;
    {
#include SNIPPET
    }
    GdiFlush();
    int ink = 0, out = 0;
    for (int i = 0; i < SIDE * SIDE; i++) if ((pixels[i] & 0xFFFFFF) != 0xFFFFFF) {
        ink++;
        out += i % SIDE < 3 || i % SIDE > 25 || i / SIDE < 3 || i / SIDE > 25;
    }
    /* Another font would show a box or nothing: the same call without the font must look different. */
    DWORD drawn[SIDE * SIDE];
    memcpy(drawn, pixels, sizeof drawn);
    RemoveFontResourceExW(words[1], FR_PRIVATE, NULL);
    memset(pixels, 255, SIDE * SIDE * 4);
    {
#include SNIPPET
    }
    GdiFlush();
    if (ink < 20 || out) return printf("%d pixels, %d of them outside\n", ink, out), 1;
    return memcmp(drawn, pixels, sizeof drawn) ? 0 : (puts("not from the font"), 1);
}
