package dev.nxnative.android;

import java.io.File;

/** dm/tools/tests/test_lite_mod.py: LiteMod.overlay from a table folder into an output folder, the levels one per group ("-" for the game's own) */
public final class LiteModJvmTest {
    public static void main(String[] a) throws Exception {
        String[] lv = new String[LiteMod.GROUPS.length];
        for (int i = 0; i < lv.length; i++) lv[i] = a[2 + i].equals("-") ? "" : a[2 + i];
        System.out.println(LiteMod.overlay(new File(a[0]), new File(a[1]), LiteMod.choice(lv)));
    }
}
