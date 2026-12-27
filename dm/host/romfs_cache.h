// The load cache (DM_ROMFS_CACHE, D2N; the Android launcher's Game settings › Load cache): game files kept on fast storage for a game whose files are slow to read. On a
// Retroid Pocket Flip 2 the SD card gave 64 KiB reads at about 1 MB/s (FUSE and the card), the phone's internal storage 14-65 MB/s; Mario Kart World read about 400 MB
// at load screens, 25 s of host time in pread, and next to nothing in races (2026-12-15, dm/games/0400C3F00006E000/README.md). The first time the game opens a file of
// the RomFS image (a .nup, a RomFS image file), a background thread copies the whole file (a NUP's compressed one decompressed) into <DM_ROMFS_CACHE>/<image key>/<path>;
// that folder is the last RomFS overlay (rom_overlay_path), so every later open of it reads the copy, and the player's mods and the launcher's own overlays, which come
// before it, still win. The image key is the image's size, its modification time and its entry count: another image (an update) gets a new folder and the old ones are
// removed. The cache stops at DM_ROMFS_CACHE_MB (default 4096; a cache already over it is cut back at the start, newest copies first: rc_trim) or when the cache's filesystem would keep under DM_ROMFS_CACHE_FREE_MB free (default 4096). The thread
// copies only while the game has not read for 300 ms (a load screen's reads come first), at the lowest priority, a file at a time through <folder>.part and a rename,
// so a file in the folder is whole. Only for the game's RomFS mount when it is an image (MountRom): a folder RomFS is read as it is
#pragma once
#include <ftw.h>
#include <pthread.h>
#include <sys/resource.h>
#include <sys/statvfs.h>

#define RC_MAX_FILE (256ull << 20)   // larger files are left to the image (a stream the game reads in parts)
#define RC_QUEUE 8192
static struct {
    int on, mi; char dir[1024]; uint64_t cap, keep_free, used, files; uint8_t *queued;
    pthread_mutex_t lock; pthread_cond_t cv; int64_t q[RC_QUEUE]; char *qp[RC_QUEUE]; int qh, qt, full_logged;
    _Atomic uint64_t last_read_ns;
} g_rc = { .lock = PTHREAD_MUTEX_INITIALIZER, .cv = PTHREAD_COND_INITIALIZER, .mi = -1 };

static uint64_t rc_now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (uint64_t)t.tv_sec * 1000000000ull + (uint64_t)t.tv_nsec; }
static void rc_note_read(void) { if (g_rc.on) atomic_store(&g_rc.last_read_ns, rc_now()); }

static uint64_t rc_sum;
static int rc_sum_cb(const char *p, const struct stat *st, int type, struct FTW *f) { (void)p; (void)f; if (type == FTW_F) { rc_sum += (uint64_t)st->st_size; g_rc.files++; } return 0; }
static int rc_rm_cb(const char *p, const struct stat *st, int type, struct FTW *f) { (void)st; (void)f; return type == FTW_DP ? rmdir(p) : unlink(p); }

// RPF2MWK: a cache over its limit (the player lowered Load cache size) is cut back before the game opens anything: the newest copies go first, so the files every start
// reads (boot, the menus: copied first) stay
typedef struct { char *path; time_t mt; uint64_t size; } rc_file;
static rc_file *rc_list; static size_t rc_n, rc_cap_n;
static int rc_list_cb(const char *p, const struct stat *st, int type, struct FTW *f) {
    (void)f; if (type != FTW_F) return 0;
    if (rc_n == rc_cap_n) { size_t c = rc_cap_n ? rc_cap_n * 2 : 1024; rc_file *n = realloc(rc_list, c * sizeof *n); if (!n) return 1; rc_list = n; rc_cap_n = c; }
    char *d = strdup(p); if (!d) return 1;
    rc_list[rc_n++] = (rc_file){ d, st->st_mtime, (uint64_t)st->st_size };
    return 0;
}
static int rc_newest_first(const void *a, const void *b) { time_t x = ((const rc_file *)a)->mt, y = ((const rc_file *)b)->mt; return (x < y) - (x > y); }
static void rc_trim(void) {
    uint64_t was = g_rc.used, files = g_rc.files;
    rc_n = 0; nftw(g_rc.dir, rc_list_cb, 16, FTW_PHYS);
    qsort(rc_list, rc_n, sizeof *rc_list, rc_newest_first);
    for (size_t i = 0; i < rc_n; i++) {
        if (g_rc.used > g_rc.cap && !unlink(rc_list[i].path)) { g_rc.used -= rc_list[i].size; g_rc.files--; }
        free(rc_list[i].path);
    }
    free(rc_list); rc_list = NULL; rc_n = rc_cap_n = 0;
    LOG("fs load cache: cut to its limit of %llu MiB: %.0f MiB in %llu files -> %.0f MiB in %llu files", (unsigned long long)(g_rc.cap >> 20),
        was / 1048576.0, (unsigned long long)files, g_rc.used / 1048576.0, (unsigned long long)g_rc.files);
}

static int rc_mkdirs(char *p) {   // the folders of the file path p
    for (char *s = strchr(p + 1, '/'); s; s = strchr(s + 1, '/')) { *s = 0; int r = mkdir(p, 0770); *s = '/'; if (r && errno != EEXIST) return 0; }
    return 1;
}

// One file: the image entry k of mount mi, as rel (the path under the RomFS root, beginning with '/'). 0: stop filling (full, no room, a write error)
static int rc_copy(int64_t k, const char *rel) {
    mount_t *m = &g_mnt[g_rc.mi]; romfs_img *img = m->img; img_ent *x = &img->e[k];
    struct statvfs vs;
    if (g_rc.used + x->b > g_rc.cap || (!statvfs(g_rc.dir, &vs) && (uint64_t)vs.f_bavail * vs.f_frsize < g_rc.keep_free + x->b)) {
        if (!g_rc.full_logged++) LOG("fs load cache full: %.0f MiB in %llu files (limit %llu MiB, keeping %llu MiB free on its storage)", g_rc.used / 1048576.0, (unsigned long long)g_rc.files,
                                     (unsigned long long)(g_rc.cap >> 20), (unsigned long long)(g_rc.keep_free >> 20));
        return 0;
    }
    char dst[2048], tmp[2100]; snprintf(dst, sizeof dst, "%s%s", g_rc.dir, rel); snprintf(tmp, sizeof tmp, "%s.part", g_rc.dir);   // outside the folder: a directory listing never sees a part
    if (!access(dst, F_OK)) return 1;
    if (!rc_mkdirs(dst)) return 1;
    int fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0660);
    if (fd < 0) { LOG("[RED] fs load cache: cannot write %s (%s): filling stopped", tmp, strerror(errno)); return 0; }
    int ok = 1;
    if (x->flags & IMG_ENT_ZSTD) {   // a NUP's compressed file: its decompressed bytes
        char why[400] = ""; const uint8_t *src = nup_z_get(img, x->a, why, sizeof why);
        if (!src) ok = 0;
        else { for (uint64_t o = 0; ok && o < x->b; ) { ssize_t w = write(fd, src + o, x->b - o); if (w <= 0) ok = 0; else o += (uint64_t)w; } nup_z_put(img, x->a); }
    } else {
        static uint8_t buf[1 << 20];
        for (uint64_t o = 0; ok && o < x->b; ) {
            size_t n = x->b - o < sizeof buf ? (size_t)(x->b - o) : sizeof buf;
            ssize_t r = pread(img->fd, buf, n, (off_t)(x->a + o));
            if (r <= 0) { ok = 0; break; }
            for (ssize_t d = 0; ok && d < r; ) { ssize_t w = write(fd, buf + d, (size_t)(r - d)); if (w <= 0) ok = 0; else d += w; }
            o += (uint64_t)r;
        }
    }
    // On disk before the rename: renamed unflushed, a power loss or a system restart leaves the name with zeros (RPF2MWK 1.0.2: 14 models and textures read
    // as zeros after the phone restarted, then the game crashed)
    if (ok && fsync(fd)) ok = 0;
    if (close(fd)) ok = 0;
    if (!ok || rename(tmp, dst)) { unlink(tmp); LOG("[RED] fs load cache: %s not copied (%s): filling stopped", rel, strerror(errno ? errno : EIO)); return 0; }
    g_rc.used += x->b; g_rc.files++;
    return 1;
}

static void *rc_thread(void *arg) {
    (void)arg; setpriority(PRIO_PROCESS, 0, 19);
#ifdef __APPLE__
    pthread_setname_np("dm load cache");
#else
    pthread_setname_np(pthread_self(), "dm load cache");
#endif
    uint64_t n = 0, bytes = 0, t_log = rc_now();
    for (;;) {
        pthread_mutex_lock(&g_rc.lock);
        while (g_rc.qh == g_rc.qt) pthread_cond_wait(&g_rc.cv, &g_rc.lock);
        int64_t k = g_rc.q[g_rc.qh % RC_QUEUE]; char *rel = g_rc.qp[g_rc.qh % RC_QUEUE]; g_rc.qh++;
        pthread_mutex_unlock(&g_rc.lock);
        while (rc_now() - atomic_load(&g_rc.last_read_ns) < 300000000ull) usleep(100000);   // after the game's own reads
        uint64_t sz = g_mnt[g_rc.mi].img->e[k].b;
        int go = rc_copy(k, rel); free(rel);
        if (!go) { g_rc.on = 0; return NULL; }
        n++; bytes += sz;
        if (rc_now() - t_log > 30000000000ull) { LOG("fs load cache: %llu files (%.0f MiB) copied in the last 30 s, %.0f MiB in %llu files in all", (unsigned long long)n, bytes / 1048576.0, g_rc.used / 1048576.0, (unsigned long long)g_rc.files); n = bytes = 0; t_log = rc_now(); }
    }
}

// At the rom mount's setup (an image mount): the folder for this image, the others removed, the folder appended to the overlay roots. Before any open of the mount
static void rc_setup(int mi) {
    const char *base = getenv("DM_ROMFS_CACHE");
    mount_t *m = &g_mnt[mi];
    if (!base || !*base || !m->img || g_rc.mi >= 0) return;   // the first image mount of the game's own files (Mario Kart World: "content")
    struct stat st; if (fstat(m->img->fd, &st)) return;
    char key[96]; snprintf(key, sizeof key, "v2-%llx-%llx-%llx", (unsigned long long)st.st_size, (unsigned long long)st.st_mtime, (unsigned long long)m->img->n);   // v2: copies flushed before their rename (an older folder may hold zeros: removed below)
    { char b[1100]; snprintf(b, sizeof b, "%s/", base);   // with its parents (the launcher's romfs-cache/ is new)
      if (!rc_mkdirs(b)) { LOG("[RED] fs load cache: cannot make %s (%s): off", base, strerror(errno)); return; } }
    DIR *d = opendir(base); struct dirent *de;
    while (d && (de = readdir(d))) {   // a cache of another image (the game updated, another dump)
        size_t kl = strlen(key);
        if (de->d_name[0] == '.' || !strncmp(de->d_name, key, kl)) continue;   // this image's folder and its part
        unsigned long long k1, k2, k3;   // only the cache's own folders (v2-<hex>-<hex>-<hex>, or v1's hex-only key): DM_ROMFS_CACHE may name a folder of the player's
        if (sscanf(de->d_name, "v2-%llx-%llx-%llx", &k1, &k2, &k3) != 3 && sscanf(de->d_name, "%llx-%llx-%llx", &k1, &k2, &k3) != 3) continue;
        char old[1300]; snprintf(old, sizeof old, "%s/%s", base, de->d_name);
        nftw(old, rc_rm_cb, 16, FTW_DEPTH | FTW_PHYS); LOG("fs load cache: %s removed (another game image)", old);
    }
    if (d) closedir(d);
    snprintf(g_rc.dir, sizeof g_rc.dir, "%s/%s", base, key);
    if (mkdir(g_rc.dir, 0770) && errno != EEXIST) return;
    { char part[1100]; snprintf(part, sizeof part, "%s.part", g_rc.dir); unlink(part); }   // a copy a previous run left
    const char *e = getenv("DM_ROMFS_CACHE_MB"); g_rc.cap = (uint64_t)(e ? atoll(e) : 4096) << 20;
    e = getenv("DM_ROMFS_CACHE_FREE_MB"); g_rc.keep_free = (uint64_t)(e ? atoll(e) : 4096) << 20;
    rc_sum = 0; g_rc.files = 0; nftw(g_rc.dir, rc_sum_cb, 16, FTW_PHYS); g_rc.used = rc_sum;
    if (g_rc.used > g_rc.cap) rc_trim();
    size_t ol = strlen(m->overlay);
    if (ol + 1 + strlen(g_rc.dir) + 1 > sizeof m->overlay) { LOG("[RED] fs load cache: the overlay list is full: off"); return; }
    if (ol) strcat(m->overlay, ":");
    strcat(m->overlay, g_rc.dir);
    g_rc.queued = calloc(m->img->n, 1); g_rc.mi = mi;
    if (!g_rc.queued) return;
    g_rc.on = 1;
    pthread_t t; pthread_create(&t, NULL, rc_thread, NULL); pthread_detach(t);
    LOG("fs load cache: %s, %.0f MiB in %llu files (limit %llu MiB; DM_ROMFS_CACHE): files the game opens from the image are copied there, and read from there next time",
        g_rc.dir, g_rc.used / 1048576.0, (unsigned long long)g_rc.files, (unsigned long long)(g_rc.cap >> 20));
}

// An open of image entry k on mount mi (path: the game's path): queued once, when the cache takes it
static void rc_opened(int mi, int64_t k, const char *path) {
    if (!g_rc.on || mi != g_rc.mi || k < 0 || (uint64_t)k >= g_mnt[mi].img->n || g_rc.queued[k]) return;
    img_ent *x = &g_mnt[mi].img->e[k];
    if (!x->type || x->b == 0 || x->b > RC_MAX_FILE || (x->flags & (IMG_ENT_DAMAGED | IMG_ENT_BADZSTD))) { g_rc.queued[k] = 1; return; }
    const char *c = strchr(path, ':'); if (!c) return;
    char rel[1024]; const char *r = c + 1;
    if (strstr(r, "/.") || strstr(r, "//")) { if (!norm_rest(r, rel, sizeof rel)) return; } else { snprintf(rel, sizeof rel, "%s%s", *r == '/' ? "" : "/", r); }
    if (rel[0] != '/') { memmove(rel + 1, rel, strlen(rel) + 1); rel[0] = '/'; }
    pthread_mutex_lock(&g_rc.lock);
    if (g_rc.qt - g_rc.qh < RC_QUEUE) { g_rc.queued[k] = 1; g_rc.q[g_rc.qt % RC_QUEUE] = k; g_rc.qp[g_rc.qt % RC_QUEUE] = strdup(rel); g_rc.qt++; pthread_cond_signal(&g_rc.cv); }
    pthread_mutex_unlock(&g_rc.lock);
}
