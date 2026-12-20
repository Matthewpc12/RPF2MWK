"""The load cache (dm/host/romfs_cache.h, DM_ROMFS_CACHE): a file the game opens from the image is copied whole into the cache folder, no .part is left, the folder
joins the mount's overlays, an older image's cache folder is removed, and anything else in DM_ROMFS_CACHE is left alone (a player may point it at a folder of theirs).
The header is compiled on its own with stand-ins for hle_fs.c's mount table, so it runs on any machine with a C compiler. Skipped without one."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HARNESS = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#define LOG(...) (fprintf(stderr, __VA_ARGS__), fputc('\n', stderr))
typedef struct { uint64_t a, b; uint32_t name; uint16_t nlen; uint8_t type, flags; } img_ent;
typedef struct { int fd; uint64_t n; img_ent *e; } romfs_img;
typedef struct { char overlay[4096]; romfs_img *img; } mount_t;
#define IMG_ENT_DAMAGED 1
#define IMG_ENT_ZSTD 4
#define IMG_ENT_BADZSTD 0x20
static mount_t g_mnt[1];
static const uint8_t *nup_z_get(romfs_img *m, uint64_t zi, char *why, size_t wn) { (void)m; (void)zi; snprintf(why, wn, "not here"); return NULL; }
static void nup_z_put(romfs_img *m, uint64_t zi) { (void)m; (void)zi; }
static int norm_rest(const char *r, char *out, size_t n) { snprintf(out, n, "%s", r); return 1; }
#include "romfs_cache.h"

static int exists(const char *p) { struct stat st; return !stat(p, &st); }
int main(int argc, char **argv) {
    const char *base = argv[1], *image = argv[2]; char p[2048];
    static uint8_t data[300000]; for (size_t i = 0; i < sizeof data; i++) data[i] = (uint8_t)(i * 7 + 3);
    int fd = open(image, O_RDWR | O_CREAT | O_TRUNC, 0600); assert(fd >= 0);
    assert(write(fd, "pad!", 4) == 4 && write(fd, data, sizeof data) == (ssize_t)sizeof data);
    img_ent e[1] = {{ .a = 4, .b = sizeof data, .type = 1 }}; romfs_img img = { fd, 1, e }; g_mnt[0].img = &img;
    snprintf(p, sizeof p, "%s/mine", base); mkdir(base, 0700); mkdir(p, 0700);
    snprintf(p, sizeof p, "%s/mine/keep.txt", base); FILE *f = fopen(p, "w"); fputs("player's", f); fclose(f);
    snprintf(p, sizeof p, "%s/v2-1-2-3", base); mkdir(p, 0700);
    snprintf(p, sizeof p, "%s/saves-2024-x", base); mkdir(p, 0700);
    setenv("DM_ROMFS_CACHE", base, 1); setenv("DM_ROMFS_CACHE_FREE_MB", "0", 1);
    rc_setup(0);
    assert(g_rc.on && strstr(g_mnt[0].overlay, g_rc.dir) && "the cache folder is an overlay");
    snprintf(p, sizeof p, "%s/mine/keep.txt", base); assert(exists(p) && "a folder of the player's stays");
    snprintf(p, sizeof p, "%s/v2-1-2-3", base); assert(!exists(p) && "another image's cache is removed");
    snprintf(p, sizeof p, "%s/saves-2024-x", base); assert(exists(p) && "not hex: not the cache's");
    rc_opened(0, 0, "content:/Model/kart.bin");
    snprintf(p, sizeof p, "%s/Model/kart.bin", g_rc.dir);
    for (int i = 0; i < 100 && !exists(p); i++) usleep(50000);
    f = fopen(p, "rb"); assert(f && "copied");
    static uint8_t got[sizeof data + 1]; size_t n = fread(got, 1, sizeof got, f); fclose(f);
    assert(n == sizeof data && !memcmp(got, data, n) && "the copy is the file");
    snprintf(p, sizeof p, "%s.part", g_rc.dir); assert(!exists(p) && "no part left");
    rc_note_read(); puts("ok"); return 0;
}
'''


@unittest.skipUnless(shutil.which('cc'), 'no C compiler')
class RomfsCache(unittest.TestCase):
    def test_copy_and_cleanup(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 't.c').write_text(HARNESS)
            r = subprocess.run(['cc', '-std=gnu11', '-Wall', '-Werror', '-pthread', '-I', str(REPO / 'dm/host'), '-o', str(t / 't'), str(t / 't.c')], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = subprocess.run([str(t / 't'), str(t / 'cache'), str(t / 'image')], capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(r.stdout.strip(), 'ok')


if __name__ == '__main__':
    unittest.main()
