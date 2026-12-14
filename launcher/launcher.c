/* Aladdin.exe: starts Disney's Aladdin (DOS, 1994) in the bundled DOSBox Staging with the settings of aladdin.ini.

   Aladdin.exe [--lang en|it] [--ask] [--log <file>] [--set <setting=value>...] [other DOSBox options...]

   First it asks the language (English, Italiano) in a small window, shown while [launcher] ask=1; its "don't ask
   again" box sets ask=0 (--ask shows it anyway; ask=1 in the ini brings it back). The choice is saved in [game]
   language (auto = Italian on an Italian Windows) and preselected next time; --lang skips the window.

   Before each start it writes:
     aladdin\*               the files of lang\en or lang\it ([game] language), only those that differ
     aladdin\SOUND.CFG        the sound setup of the original SETSND program ([sound] sound)
     aladdin\ALADDIN.EXE      the default key table ([controls]), only when it changes
     dosbox\aladdin-run.conf  display and speed settings, loaded after dosbox-staging.conf
   then runs dosbox\dosbox.exe (a console program) without a console window. Nothing is written outside the
   game folder and nothing goes to the registry: DOSBox Staging runs portable because dosbox-staging.conf sits
   next to dosbox.exe. --log saves DOSBox's log; other arguments are passed to DOSBox. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>
#include <commctrl.h>
#include <stdio.h>
#include <string.h>

/* Default keys: 7 PC scan codes at this file offset of ALADDIN.EXE (see set_keys). */
#define KEYS_OFFSET 0x4AC6
#define EXE_SIZE 156024

static char g_dir[MAX_PATH], g_ini[MAX_PATH];

static void ini_get(const char *section, const char *key, const char *def, char *out, DWORD size)
{
    GetPrivateProfileStringA(section, key, def, out, size, g_ini);
    char *c = strchr(out, ';');            /* allow "value ; comment" */
    if (c) *c = 0;
    for (size_t n = strlen(out); n && (out[n - 1] == ' ' || out[n - 1] == '\t'); n--) out[n - 1] = 0;
    char *s = out;
    while (*s == ' ' || *s == '\t') s++;
    memmove(out, s, strlen(s) + 1);
    CharLowerA(out);
}

static BOOL is_on(const char *v) { return !strcmp(v, "on") || !strcmp(v, "1") || !strcmp(v, "yes") || !strcmp(v, "true"); }

static void fail(const char *fmt, const char *arg)
{
    char msg[512];
    _snprintf(msg, sizeof msg, fmt, arg);
    MessageBoxA(NULL, msg, "Disney's Aladdin", MB_ICONERROR);
    ExitProcess(1);
}

static HANDLE open_file(const char *name, DWORD access, DWORD disposition)
{
    char path[MAX_PATH];
    wsprintfA(path, "%s\\%s", g_dir, name);
    HANDLE f = CreateFileA(path, access, 0, NULL, disposition, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) fail("Cannot open %s", path);
    return f;
}

static void write_file(const char *name, const void *data, DWORD size)
{
    HANDLE f = open_file(name, GENERIC_WRITE, CREATE_ALWAYS);
    DWORD done;
    if (!WriteFile(f, data, size, &done, NULL) || done != size) fail("Cannot write %s", name);
    CloseHandle(f);
}

static BOOL read_all(const char *path, char **data, DWORD *size)
{
    HANDLE f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return FALSE;
    *size = GetFileSize(f, NULL);
    *data = HeapAlloc(GetProcessHeap(), 0, *size + 1);
    DWORD done;
    BOOL ok = ReadFile(f, *data, *size, &done, NULL) && done == *size;
    CloseHandle(f);
    return ok;
}

/* Equal size and bytes, ignoring the key table of ALADDIN.EXE (set_keys rewrites it). */
static BOOL same_file(const char *a, const char *b)
{
    char *da = NULL, *db = NULL;
    DWORD na = 0, nb = 0;
    BOOL same = read_all(a, &da, &na) && read_all(b, &db, &nb) && na == nb;
    if (same && na > KEYS_OFFSET + 7) {
        memcpy(db + KEYS_OFFSET, da + KEYS_OFFSET, 7);
    }
    same = same && !memcmp(da, db, na);
    if (da) HeapFree(GetProcessHeap(), 0, da);
    if (db) HeapFree(GetProcessHeap(), 0, db);
    return same;
}

/* SOUND.CFG (55 bytes) as SETSND.EXE writes it. Sound Blaster 16: card 1, name, port 220h, IRQ 7, DMA 1,
   44100 Hz; the last byte is 0FFh for "Play enhanced music: yes" (as GOG's file; without it the music is mixed
   with a high whine). No sound: card 0FFh. */
static void write_sound_cfg(BOOL sound)
{
    unsigned char cfg[55] = { 0 };
    if (sound) {
        cfg[0] = 1; cfg[2] = 1;
        memcpy(cfg + 3, "Sound Blaster 16", 16);
        static const unsigned char hw[] = { 0x20, 0x02, 0x07, 0x01, 0xA0, 0x0F, 0x44, 0xAC, 0x00, 0x01, 0x01 };
        memcpy(cfg + 0x23, hw, sizeof hw);
        cfg[54] = 0xFF;
    } else {
        cfg[0] = 0xFF;
        cfg[0x23] = 0x42;
        cfg[0x29] = 0x44; cfg[0x2A] = 0xAC; cfg[0x2D] = 0x01;
    }
    write_file("aladdin\\SOUND.CFG", cfg, sizeof cfg);
}

/* --- language window ------------------------------------------------------------------------------------------ */
#define ID_LANG 100        /* + index in g_langs */
#define ID_DONT_ASK 120
#define BUTTON_W 130
#define WIDTH (ARRAYSIZE(g_langs) * (BUTTON_W + 10) + 30)

static const struct { const char *code; const wchar_t *name; } g_langs[] = { { "en", L"English" }, { "it", L"Italiano" } };
static int g_choice = -1;
static BOOL g_dont_ask;

static int lang_index(const char *code)
{
    for (int i = 0; i < ARRAYSIZE(g_langs); i++)
        if (!strcmp(code, g_langs[i].code)) return i;
    return -1;
}

static LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case WM_COMMAND:
        if (LOWORD(wp) >= ID_LANG && LOWORD(wp) < ID_LANG + ARRAYSIZE(g_langs)) {
            g_choice = LOWORD(wp) - ID_LANG;
            g_dont_ask = IsDlgButtonChecked(hwnd, ID_DONT_ASK) == BST_CHECKED;
            DestroyWindow(hwnd);
        }
        return 0;
    case WM_CTLCOLORSTATIC:
        SetBkMode((HDC)wp, TRANSPARENT);
        return (LRESULT)GetSysColorBrush(COLOR_WINDOW);
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static HWND child(HWND parent, const wchar_t *cls, const wchar_t *text, DWORD style, int x, int y, int w, int h, int id,
                  HFONT font, UINT dpi)
{
    HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | style, MulDiv(x, dpi, 96), MulDiv(y, dpi, 96),
                             MulDiv(w, dpi, 96), MulDiv(h, dpi, 96), parent, (HMENU)(INT_PTR)id, NULL, NULL);
    SendMessageW(c, WM_SETFONT, (WPARAM)font, FALSE);
    return c;
}

/* The window: title, a button for each language, "don't ask again". Returns the index, -1 if closed. */
static int ask(HINSTANCE inst, int last)
{
    INITCOMMONCONTROLSEX icc = { sizeof icc, ICC_STANDARD_CLASSES };
    InitCommonControlsEx(&icc);
    UINT dpi = GetDpiForSystem();
    NONCLIENTMETRICSW ncm = { sizeof ncm };
    SystemParametersInfoW(SPI_GETNONCLIENTMETRICS, sizeof ncm, &ncm, 0);
    ncm.lfMessageFont.lfHeight = -MulDiv(10, dpi, 72);
    HFONT font = CreateFontIndirectW(&ncm.lfMessageFont);
    ncm.lfMessageFont.lfWeight = FW_SEMIBOLD;
    ncm.lfMessageFont.lfHeight = -MulDiv(11, dpi, 72);
    HFONT title = CreateFontIndirectW(&ncm.lfMessageFont);
    ncm.lfMessageFont.lfHeight = -MulDiv(13, dpi, 72);
    HFONT big = CreateFontIndirectW(&ncm.lfMessageFont);

    HICON icon = LoadIconW(inst, MAKEINTRESOURCEW(1));
    WNDCLASSEXW wc = { sizeof wc, 0, wnd_proc, 0, 0, inst, icon, LoadCursor(NULL, IDC_ARROW),
                       GetSysColorBrush(COLOR_WINDOW), NULL, L"AladdinLauncher", icon };
    RegisterClassExW(&wc);
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    RECT r = { 0, 0, MulDiv(WIDTH, dpi, 96), MulDiv(176, dpi, 96) };
    AdjustWindowRectExForDpi(&r, style, FALSE, 0, dpi);
    int w = r.right - r.left, h = r.bottom - r.top;
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"Disney's Aladdin", style,
                                (GetSystemMetrics(SM_CXSCREEN) - w) / 2, (GetSystemMetrics(SM_CYSCREEN) - h) / 2, w, h,
                                NULL, NULL, inst, NULL);
    child(hwnd, L"STATIC", L"Lingua / Language", SS_CENTER, 10, 20, WIDTH - 20, 26, 0, title, dpi);
    for (int i = 0; i < ARRAYSIZE(g_langs); i++)
        child(hwnd, L"BUTTON", g_langs[i].name, (i == last ? BS_DEFPUSHBUTTON : BS_PUSHBUTTON) | WS_TABSTOP,
              20 + i * (BUTTON_W + 10), 60, BUTTON_W, 44, ID_LANG + i, big, dpi);
    child(hwnd, L"BUTTON", L"Non chiedere più / Don't ask again", BS_AUTOCHECKBOX | WS_TABSTOP, 20, 126, WIDTH - 40,
          24, ID_DONT_ASK, font, dpi);
    SetFocus(GetDlgItem(hwnd, ID_LANG + last));
    ShowWindow(hwnd, SW_SHOWNORMAL);
    SetForegroundWindow(hwnd);

    MSG m;
    while (GetMessageW(&m, NULL, 0, 0) > 0) {
        if (IsDialogMessageW(hwnd, &m)) continue;
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    DeleteObject(font);
    DeleteObject(title);
    DeleteObject(big);
    return g_choice;
}

/* The language: --lang, else the window while [launcher] ask=1, else [game] language (auto = Italian on an Italian
   Windows). The choice is saved in [game] language. Returns -1 if the window was closed. */
static int choose_language(HINSTANCE inst, int lang, BOOL force_ask)
{
    char saved[16], asking[8];
    ini_get("game", "language", "auto", saved, sizeof saved);
    ini_get("launcher", "ask", "1", asking, sizeof asking);
    int last = lang_index(saved);
    if (last < 0) last = lang_index(PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_ITALIAN ? "it" : "en");
    if (lang < 0 && (force_ask || strcmp(asking, "0"))) {
        lang = ask(inst, last);
        if (lang < 0) return -1;
        if (g_dont_ask) WritePrivateProfileStringA("launcher", "ask", "0", g_ini);
    }
    if (lang < 0) lang = last;
    if (strcmp(saved, g_langs[lang].code)) WritePrivateProfileStringA("game", "language", g_langs[lang].code, g_ini);
    return lang;
}

/* lang\<code>\ holds the files that change with the language (ALADDIN.EXE, the story font, the pictures with words):
   copy the ones that differ into aladdin\. Runs before set_keys, which patches the copied ALADDIN.EXE. */
static void set_language(const char *lang)
{
    char pattern[MAX_PATH];
    wsprintfA(pattern, "%s\\lang\\%s\\*", g_dir, lang);
    WIN32_FIND_DATAA fd;
    HANDLE find = FindFirstFileA(pattern, &fd);
    if (find == INVALID_HANDLE_VALUE) fail("Missing folder lang\\%s", lang);
    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        char src[MAX_PATH], dst[MAX_PATH];
        wsprintfA(src, "%s\\lang\\%s\\%s", g_dir, lang, fd.cFileName);
        wsprintfA(dst, "%s\\aladdin\\%s", g_dir, fd.cFileName);
        if (!same_file(src, dst) && !CopyFileA(src, dst, FALSE)) fail("Cannot write %s", dst);
    } while (FindNextFileA(find, &fd));
    FindClose(find);
}

/* Default keys: 7 PC scan codes (left, right, look up, crouch, slash, throw, jump) at file offset 4AC6h of
   ALADDIN.EXE (segment 1318h:1146h once loaded). The game copies them at start; Options > Redefine Keys changes
   only the copy in memory. */

static int scan_code(const char *name)
{
    static const struct { const char *name; int code; } keys[] = {
        { "left", 0x4B }, { "right", 0x4D }, { "up", 0x48 }, { "down", 0x50 }, { "space", 0x39 },
        { "enter", 0x1C }, { "ctrl", 0x1D }, { "alt", 0x38 }, { "shift", 0x2A }, { "tab", 0x0F },
        { "comma", 0x33 }, { "period", 0x34 }, { "slash", 0x35 }, { "semicolon", 0x27 }, { "quote", 0x28 },
        { "minus", 0x0C }, { "equals", 0x0D }, { "home", 0x47 }, { "end", 0x4F }, { "insert", 0x52 },
        { "delete", 0x53 }, { "pageup", 0x49 }, { "pagedown", 0x51 },
    };
    static const char *rows[] = { "1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm" };
    static const int first[] = { 0x02, 0x10, 0x1E, 0x2C };
    for (size_t i = 0; i < sizeof keys / sizeof *keys; i++)
        if (!strcmp(name, keys[i].name)) return keys[i].code;
    if (name[0] && !name[1] && name[0] != 'p')
        for (int r = 0; r < 4; r++) {
            const char *c = strchr(rows[r], name[0]);
            if (c) return first[r] + (int)(c - rows[r]);
        }
    return -1;
}

static void set_keys(void)
{
    static const char *actions[] = { "left", "right", "look_up", "crouch", "slash", "throw", "jump" };
    static const char *defaults[] = { "left", "right", "up", "down", "ctrl", "alt", "space" };
    unsigned char want[7], have[7];
    for (int i = 0; i < 7; i++) {
        char name[32];
        ini_get("controls", actions[i], defaults[i], name, sizeof name);
        int code = scan_code(name);
        if (code < 0) fail("aladdin.ini: [controls] unknown key \"%s\"", name);
        want[i] = (unsigned char)code;
    }
    HANDLE f = open_file("aladdin\\ALADDIN.EXE", GENERIC_READ | GENERIC_WRITE, OPEN_EXISTING);
    DWORD done;
    if (GetFileSize(f, NULL) != EXE_SIZE || SetFilePointer(f, KEYS_OFFSET, NULL, FILE_BEGIN) != KEYS_OFFSET ||
        !ReadFile(f, have, 7, &done, NULL) || done != 7)
        fail("%s", "aladdin\\ALADDIN.EXE is not the expected version");
    if (memcmp(want, have, 7)) {
        SetFilePointer(f, KEYS_OFFSET, NULL, FILE_BEGIN);
        if (!WriteFile(f, want, 7, &done, NULL) || done != 7) fail("Cannot write %s", "aladdin\\ALADDIN.EXE");
    }
    CloseHandle(f);
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE prev, LPSTR cmd, int show)
{
    (void)prev; (void)cmd; (void)show;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    GetModuleFileNameA(NULL, g_dir, MAX_PATH);
    *strrchr(g_dir, '\\') = 0;
    wsprintfA(g_ini, "%s\\aladdin.ini", g_dir);

    /* our own options, the rest goes to DOSBox */
    int argc, lang = -1;
    BOOL force_ask = FALSE;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    char log[MAX_PATH] = "";
    static char line[8192];
    int len = wsprintfA(line, "\"%s\\dosbox\\dosbox.exe\" --conf dosbox-staging.conf --conf aladdin-run.conf", g_dir);
    for (int i = 1; argv && i < argc; i++) {
        char a[1024];
        WideCharToMultiByte(CP_ACP, 0, argv[i], -1, a, sizeof a, NULL, NULL);
        if (!strcmp(a, "--log") && i + 1 < argc) {
            WideCharToMultiByte(CP_ACP, 0, argv[++i], -1, log, sizeof log, NULL, NULL);
        } else if (!strcmp(a, "--lang") && i + 1 < argc) {
            WideCharToMultiByte(CP_ACP, 0, argv[++i], -1, a, sizeof a, NULL, NULL);
            CharLowerA(a);
            if ((lang = lang_index(a)) < 0) fail("--lang: unknown language \"%s\" (en, it)", a);
        } else if (!strcmp(a, "--ask")) {
            force_ask = TRUE;
        } else if (len + (int)strlen(a) + 4 < (int)sizeof line) {
            len += wsprintfA(line + len, " \"%s\"", a);
        }
    }
    if (argv) LocalFree(argv);

    lang = choose_language(inst, lang, force_ask);
    if (lang < 0) return 0;

    char full[16], shader[64], aspect[16], cycles[32], sound[16];
    ini_get("display", "fullscreen", "on", full, sizeof full);
    ini_get("display", "shader", "sharp", shader, sizeof shader);
    ini_get("display", "aspect", "on", aspect, sizeof aspect);
    ini_get("sound", "sound", "on", sound, sizeof sound);
    ini_get("game", "cycles", "max", cycles, sizeof cycles);

    set_language(g_langs[lang].code);
    write_sound_cfg(is_on(sound));
    set_keys();

    /* shader: sharp (crisp pixels), crt (CRT monitor emulation), smooth (bilinear) or any DOSBox shader name */
    const char *glshader = shader, *adjust = "off";
    if (!strcmp(shader, "sharp")) glshader = "interpolation/sharp";
    else if (!strcmp(shader, "crt")) { glshader = "crt-auto"; adjust = "on"; }
    else if (!strcmp(shader, "smooth")) glshader = "interpolation/bilinear";

    char conf[1024];
    int n = wsprintfA(conf,
        "# Written by Aladdin.exe from aladdin.ini at every start: edit aladdin.ini instead.\r\n"
        "[sdl]\r\nfullscreen = %s\r\n"
        "[render]\r\nshader = %s\r\nimage_adjustments = %s\r\naspect = %s\r\n"
        "[cpu]\r\ncpu_cycles = %s\r\ncpu_cycles_protected = %s\r\n"
        "[sblaster]\r\nsbtype = %s\r\n",
        is_on(full) ? "on" : "off", glshader, adjust, is_on(aspect) ? "on" : "off", cycles, cycles,
        is_on(sound) ? "sb16" : "none");
    write_file("dosbox\\aladdin-run.conf", conf, n);

    char dosbox_dir[MAX_PATH];
    wsprintfA(dosbox_dir, "%s\\dosbox", g_dir);
    STARTUPINFOA si = { sizeof si };
    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, TRUE };
    HANDLE logf = INVALID_HANDLE_VALUE;
    if (*log) {
        logf = CreateFileA(log, GENERIC_WRITE, FILE_SHARE_READ, &sa, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (logf != INVALID_HANDLE_VALUE) {
            si.dwFlags = STARTF_USESTDHANDLES;
            si.hStdInput = CreateFileA("NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);
            si.hStdOutput = si.hStdError = logf;
        }
    }
    PROCESS_INFORMATION pi;
    if (!CreateProcessA(NULL, line, NULL, NULL, logf != INVALID_HANDLE_VALUE, CREATE_NO_WINDOW, NULL, dosbox_dir,
                        &si, &pi))
        fail("Cannot start %s\\dosbox.exe", dosbox_dir);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    if (logf != INVALID_HANDLE_VALUE) CloseHandle(logf);
    return 0;
}
