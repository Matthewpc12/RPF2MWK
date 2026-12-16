package dev.nxnative.android;

import android.os.Build;

import java.util.List;

/**
 * D2N: Game settings › Graphics › Snapdragon 865 tuning (Retroid Pocket 5, Retroid Pocket Flip 2: Adreno 650, 8 GB). On by default where the chip is a Snapdragon 865 or
 * 870 (SM8250, board "kona"), off elsewhere; the player can switch it either way. A device preset the player chose, not a driver difference: the host still keys those on
 * what the driver reports. At a start it adds texture options that save the Adreno 650 texture bandwidth (before the Advanced rows, which win); the page's button sets the
 * Graphics cards to the levels below.
 */
final class Sd865 {
    private Sd865() {}

    /** The Graphics levels the button sets (LiteMod.GROUPS order): Ultra is left out (the user's first run of it felt slow) */
    static final String[] LEVELS = {"low", "low", "low", "lite", "low", "lite", "low", "low"};

    static boolean found() {
        String soc = Build.VERSION.SDK_INT >= 31 ? Build.SOC_MODEL : "";
        return soc != null && soc.toUpperCase(java.util.Locale.ROOT).startsWith("SM8250") || "kona".equalsIgnoreCase(Build.BOARD);
    }

    /** The start's lines (GameActivity.settingsEnv): anisotropic filtering at most 2x and texture detail +0.5 on the samplers the game filters anisotropically (vka_tex.c) */
    static void env(List<String> env) {
        env.add("DM_VK_ANISO=2");
        env.add("DM_VK_TEX_LOD_BIAS=0.5");
    }
}
