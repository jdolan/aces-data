// drive.c: a dylib that plays $DRIVE_SCRIPT into the game that loads it, a line at a time: sleep <ms>, key <name>,
// text <chars>, click <x> <y>, cmd <console command>, state
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static SDL_WindowID window(void) {
  int n = 0; SDL_Window **w = SDL_GetWindows(&n);
  SDL_WindowID id = n ? SDL_GetWindowID(w[0]) : 0; SDL_free(w); return id;
}
static void *run(void *arg) {
  FILE *f = fopen(getenv("DRIVE_SCRIPT"), "r"); char line[256];
  void (*add)(const char *) = dlsym(RTLD_DEFAULT, "Cbuf_AddText");
  int *state = dlsym(RTLD_DEFAULT, "cls");
  while (f && fgets(line, sizeof(line), f)) {
    line[strcspn(line, "\n")] = 0;
    char *a = strchr(line, ' '); if (a) *a++ = 0; else a = "";
    SDL_Event e; memset(&e, 0, sizeof(e));
    if (!strcmp(line, "sleep")) usleep(atoi(a) * 1000);
    else if (!strcmp(line, "cmd")) { char c[300]; snprintf(c, sizeof(c), "%s\n", a); if (add) add(c); }
    else if (!strcmp(line, "state")) { fprintf(stderr, "DRIVE state %d %s\n", state ? *state : -1, a); }
    else if (!strcmp(line, "key")) {
      for (int down = 1; down >= 0; down--) {
        e.type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP; e.key.windowID = window(); e.key.down = down;
        e.key.key = SDL_GetKeyFromName(a); e.key.scancode = SDL_GetScancodeFromName(a);
        SDL_PushEvent(&e); usleep(60000);
      }
    } else if (!strcmp(line, "text")) {
      e.type = SDL_EVENT_TEXT_INPUT; e.text.windowID = window(); e.text.text = strdup(a); SDL_PushEvent(&e);
    } else if (!strcmp(line, "settle")) { // how long until the game has drawn the last click, and looks for events again
      Uint64 t = SDL_GetTicks(); usleep(4000);
      for (int i = 0; i < 2; i++) { memset(&e, 0, sizeof(e)); e.type = SDL_EVENT_USER; SDL_PushEvent(&e); while (SDL_HasEvent(SDL_EVENT_USER)) usleep(1000); }
      fprintf(stderr, "DRIVE settled in %d ms after %s\n", (int) (SDL_GetTicks() - t), a);
    } else if (!strcmp(line, "click")) {
      float x = 0, y = 0; sscanf(a, "%f %f", &x, &y);
      e.type = SDL_EVENT_MOUSE_MOTION; e.motion.windowID = window(); e.motion.x = x; e.motion.y = y; SDL_PushEvent(&e); usleep(60000);
      for (int down = 1; down >= 0; down--) {
        memset(&e, 0, sizeof(e)); e.type = down ? SDL_EVENT_MOUSE_BUTTON_DOWN : SDL_EVENT_MOUSE_BUTTON_UP;
        e.button.windowID = window(); e.button.button = SDL_BUTTON_LEFT; e.button.down = down; e.button.clicks = 1;
        e.button.x = x; e.button.y = y; SDL_PushEvent(&e); usleep(60000);
      }
    }
    fflush(stderr);
  }
  return NULL;
}
__attribute__((constructor)) static void start(void) { pthread_t t; if (getenv("DRIVE_SCRIPT")) pthread_create(&t, NULL, run, NULL); }
// a crash of a test game shows no box on the user's screen
static bool quiet(const SDL_MessageBoxData *data, int *button) { fprintf(stderr, "DRIVE crash box: %s\n", data->title); if (button) *button = 0; return true; }
__attribute__((used, section("__DATA,__interpose"))) static struct { const void *a, *b; } interpose[] = { { (const void *) quiet, (const void *) SDL_ShowMessageBox } };
