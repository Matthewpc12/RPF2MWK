package dev.nxnative.android;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;

/**
 * Game settings › Graphics (a profile with lite_archive): the chosen level of each setting written as a RomFS overlay at a start. Prepare's pack step put the game's
 * parameter archive, decompressed, and the words each setting's levels change into the pack (scripts/lite_mod.py: lite/base.sarc, lite/words.tsv, pack.tsv's
 * lite_table row); this writes the archive with the chosen words into one zstd frame of raw blocks (lite_mod.raw_frame is its model; the game reads the frame's
 * content, whose size is the one its resource size table holds) into the app's own folder (a pack may be read-only), kept while the choice and the table are the same. Plain Java: dm/tools/tests/test_lite_mod.py runs it.
 */
final class LiteMod {
    private LiteMod() {}

    static final int VERSION = 12;   // scripts/lite_mod.py VERSION: a pack with another asks for Prepare again (Pack.liteMissing)
    static final String[] GROUPS = {"detail", "light", "grass", "model", "polygon", "far", "vfx", "racers"};   // lite_mod.GROUPS
    static final String[] LEVELS = {"lite", "low", "ultra", "extreme"};   // lite_mod.LEVELS; "" is the game's own
    private static final int BLOCK = 128 * 1024;

    /** "group=level,…" of the groups not at the game's own, in GROUPS order; "" when all are (levels: one per group, "" for the game's own) */
    static String choice(String[] levels) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < GROUPS.length; i++) if (!levels[i].isEmpty()) b.append(b.length() == 0 ? "" : ",").append(GROUPS[i]).append('=').append(levels[i]);
        return b.toString();
    }

    /** Writes the overlay for this choice (choice() of a non-empty one) from the pack's table folder into out → out, the folder to pass as DM_ROMFS_OVERLAY */
    static File overlay(File table, File out, String choice) throws IOException {
        File stamp = new File(out, "choice.txt");
        File words = new File(table, "words.tsv"), base = new File(table, "base.sarc");
        String key = choice + "\n" + table.getCanonicalPath() + " " + words.length() + " " + words.lastModified() + " " + base.length() + "\n";
        List<String> lines = Files.readAllLines(words.toPath(), StandardCharsets.UTF_8);
        String arch = null;
        for (String l : lines) if (l.startsWith("archive\t")) arch = l.substring(8);
        if (arch == null || arch.contains("..")) throw new IOException(words + ": no archive row");
        File dst = new File(out, arch);
        if (dst.isFile() && stamp.isFile() && new String(Files.readAllBytes(stamp.toPath()), StandardCharsets.UTF_8).equals(key)) return out;
        int[] lv = new int[GROUPS.length];
        for (int i = 0; i < GROUPS.length; i++) lv[i] = -1;
        for (String c : choice.split(",")) {
            String[] kv = c.split("=", 2);
            int g = java.util.Arrays.asList(GROUPS).indexOf(kv[0]), l = kv.length == 2 ? java.util.Arrays.asList(LEVELS).indexOf(kv[1]) : -1;
            if (g < 0 || l < 0) throw new IOException("graphics choice " + c + ": unknown");
            lv[g] = l;
        }
        byte[] data = Files.readAllBytes(base.toPath());
        for (String l : lines) {
            if (l.isEmpty() || l.startsWith("#") || l.startsWith("archive\t")) continue;
            String[] c = l.split("\t");
            if (c[0].equals("size")) { if (Long.parseLong(c[1]) != data.length) throw new IOException(base + ": not the size words.tsv was made for"); continue; }
            int g = java.util.Arrays.asList(GROUPS).indexOf(c[1]);
            if (c.length != 2 + LEVELS.length || g < 0) throw new IOException(words + ": bad row " + l);
            if (lv[g] < 0) continue;
            int at = Integer.parseInt(c[0]);
            String hex = c[2 + lv[g]];
            if (at < 0 || at + 4 > data.length || hex.length() != 8) throw new IOException(words + ": bad row " + l);
            for (int k = 0; k < 4; k++) data[at + k] = (byte) Integer.parseInt(hex.substring(2 * k, 2 * k + 2), 16);
        }
        if (stamp.exists() && !stamp.delete()) throw new IOException(stamp + ": cannot delete");
        File dir = dst.getParentFile(), tmp = new File(dir, dst.getName() + ".partial");
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException(dir + ": cannot create");
        try (OutputStream o = new FileOutputStream(tmp)) { frame(data, o); }
        if (!tmp.renameTo(dst)) { if (!dst.delete() || !tmp.renameTo(dst)) throw new IOException(dst + ": cannot write"); }
        Files.write(stamp.toPath(), key.getBytes(StandardCharsets.UTF_8));
        return out;
    }

    /** One zstd frame of raw blocks: single segment, a 4-byte content size, no checksum (lite_mod.raw_frame) */
    static void frame(byte[] d, OutputStream o) throws IOException {
        o.write(new byte[] {0x28, (byte) 0xB5, 0x2F, (byte) 0xFD, (byte) 0xA0, (byte) d.length, (byte) (d.length >> 8), (byte) (d.length >> 16), (byte) (d.length >> 24)});
        int i = 0;
        do {
            int n = Math.min(BLOCK, d.length - i), h = n << 3 | (i + n >= d.length ? 1 : 0);
            o.write(new byte[] {(byte) h, (byte) (h >> 8), (byte) (h >> 16)});
            o.write(d, i, n);
            i += n;
        } while (i < d.length);
    }
}
