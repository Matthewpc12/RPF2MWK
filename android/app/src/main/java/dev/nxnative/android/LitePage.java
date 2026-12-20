package dev.nxnative.android;

import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/**
 * Game settings › Performance › Graphics (a profile with lite_archive): the page of the game's own quality settings and the Snapdragon 865 tuning (Sd865), laid out as Advanced's (AdvancedPage: a header
 * with Back, a card per setting with chips). A preset row sets every setting at once; each setting has Default, Balanced, Low, Performance and Ultra performance. GameActivity writes the
 * choice at the next start (LiteMod).
 */
final class LitePage {
    private LitePage() {}

    private static final int[] TITLES = {R.string.d2n_lite_detail, R.string.d2n_lite_light, R.string.d2n_lite_grass, R.string.d2n_lite_model, R.string.d2n_lite_polygon, R.string.d2n_lite_far, R.string.d2n_lite_vfx, R.string.d2n_lite_racers};   // LiteMod.GROUPS
    private static final int[] ABOUT = {R.string.d2n_lite_detail_about, R.string.d2n_lite_light_about, R.string.d2n_lite_grass_about, R.string.d2n_lite_model_about, R.string.d2n_lite_polygon_about, R.string.d2n_lite_far_about, R.string.d2n_lite_vfx_about, R.string.d2n_lite_racers_about};

    static List<String[]> chips() {
        List<String[]> c = new ArrayList<>();
        c.add(new String[] {Tx.s(R.string.d2n_lite_off), ""});
        c.add(new String[] {Tx.s(R.string.d2n_lite_lite), "lite"});
        c.add(new String[] {Tx.s(R.string.d2n_lite_low), "low"});
        c.add(new String[] {Tx.s(R.string.d2n_lite_ultra), "ultra"});
        c.add(new String[] {Tx.s(R.string.rpf_lite_extreme), "extreme"});
        return c;
    }

    /** Whether every part is at this level (RPF2MWK: Ultra performance everywhere also lowers the resolution, GameActivity) */
    static boolean allAt(android.content.Context c, String titleId, String level) {
        for (String g : LiteMod.GROUPS) if (!Prefs.lite(c, titleId, g).equals(level)) return false;
        return true;
    }

    /** The row's value on the game's page: Game's own, a level when all settings share it, else Custom */
    static String summary(MainActivity a, String titleId) {
        String first = Prefs.lite(a, titleId, LiteMod.GROUPS[0]);
        for (String g : LiteMod.GROUPS) if (!Prefs.lite(a, titleId, g).equals(first)) return Tx.s(R.string.d2n_lite_custom);
        for (String[] c : chips()) if (c[1].equals(first)) return c[0];
        return Tx.s(R.string.d2n_lite_custom);
    }

    /** The page's content (MainActivity.build, as AdvancedPage.build) */
    static void build(MainActivity a, LinearLayout content, Game g, Runnable back) {
        String id = g.titleId;
        content.addView(Ui.header(a, Ui.back(a, v -> back.run()), Tx.s(R.string.d2n_graphics), g.name, null));
        Ui.add(content, Ui.small(a, Tx.s(R.string.d2n_lite_page_intro)), 6);
        if (Pack.liteMissing(new File(g.packDir == null ? "" : g.packDir), id)) {
            TextView w = Ui.small(a, Tx.s(R.string.d2n_lite_prepare));
            w.setTextColor(Ui.col(a, R.color.bn_danger));
            Ui.add(content, w, 6);
        }
        if (Prefs.steps(id) && Prefs.hold60(a, id) && !Prefs.decouple(a, id)) {   // one step a frame: a frame over 1/60 s plays the game slower (Prefs.hold60), what a lighter level makes steady
            TextView w = Ui.small(a, Tx.s(R.string.d2n_lite_hold60));
            w.setTextColor(Ui.col(a, R.color.bn_danger));
            Ui.add(content, w, 6);
        }
        if (Mods.on(ModsUi.root(a, id), Prefs.modsOff(a, id)) > 0) {
            TextView w = Ui.small(a, Tx.s(R.string.d2n_lite_warning));
            w.setTextColor(Ui.col(a, R.color.bn_danger));
            Ui.add(content, w, 6);
        }
        List<Runnable> restyle = new ArrayList<>();   // every card's chips styled again after a tap (the views stay: a controller's focus stays on the chip)
        List<String[]> tune = new ArrayList<>();
        tune.add(new String[] {Tx.s(Sd865.found() ? R.string.d2n_sd865_auto_on : R.string.d2n_sd865_auto_off), ""});
        tune.add(new String[] {Tx.s(R.string.d2n_sd865_on), "on"});
        tune.add(new String[] {Tx.s(R.string.d2n_sd865_off), "off"});
        View tc = card(a, Tx.s(R.string.d2n_sd865), Tx.s(R.string.d2n_sd865_about), tune, false, () -> Prefs.sd865(a, id), v -> Prefs.sd865(a, id, v), restyle);
        content.addView(tc);
        Ui.add(content, AdvancedPage.pill(a, Tx.s(R.string.d2n_sd865_levels), v -> {
            for (int i = 0; i < LiteMod.GROUPS.length; i++) Prefs.lite(a, id, LiteMod.GROUPS[i], Sd865.LEVELS[i]);
            for (Runnable r : restyle) r.run();
        }), 4);
        content.addView(card(a, Tx.s(R.string.d2n_lite_all), Tx.s(R.string.d2n_lite_all_about), chips(), true, () -> {
            String all = null;   // the preset: the level every setting shares, else none selected
            for (String grp : LiteMod.GROUPS) { String v = Prefs.lite(a, id, grp); all = all == null || all.equals(v) ? v : NONE; }
            return all;
        }, v -> { for (String grp : LiteMod.GROUPS) Prefs.lite(a, id, grp, v); }, restyle));
        for (int i = 0; i < LiteMod.GROUPS.length; i++) {
            String grp = LiteMod.GROUPS[i];
            content.addView(card(a, Tx.s(TITLES[i]), Tx.s(ABOUT[i]), chips(), true, () -> Prefs.lite(a, id, grp), v -> Prefs.lite(a, id, grp, v), restyle));
        }
        if (Prefs.skipLayersGame(id)) {   // RPF2MWK: the profile's skip_layers as Post effects (GameActivity passes them as DM_VK_SKIP_FS); the Speedhack row is left out for this page's games
            List<String[]> fx = new ArrayList<>();
            fx.add(new String[] {Tx.s(R.string.rpf_post_fx_on), ""});
            fx.add(new String[] {Tx.s(R.string.rpf_post_fx_off), "off"});
            content.addView(card(a, Tx.s(R.string.rpf_post_fx), Tx.s(R.string.rpf_post_fx_about), fx, true, () -> Prefs.skipLayers(a, id) ? "off" : "",
                    v -> Prefs.skipLayers(a, id, v.equals("off")), restyle));
        }
        for (Runnable r : restyle) r.run();
    }

    private static final String NONE = "\u0000";   // no chip selected (the preset of mixed levels)

    private static View card(MainActivity a, String title, String about, List<String[]> chips, boolean experimental, java.util.function.Supplier<String> own,
                             java.util.function.Consumer<String> set, List<Runnable> restyle) {
        LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(0, Ui.dp(a, 12), 0, Ui.dp(a, 6));
        LinearLayout t = new LinearLayout(a);
        t.setOrientation(LinearLayout.HORIZONTAL);
        t.setGravity(android.view.Gravity.CENTER_VERTICAL);
        t.addView(Ui.text(a, title, 16, R.color.bn_text, 700), Ui.wrap());
        if (experimental) {
            LinearLayout.LayoutParams bp = Ui.wrap();
            bp.setMarginStart(Ui.dp(a, 8));
            t.addView(Ui.tag(a, Tx.s(R.string.game_experimental), true), bp);
        }
        box.addView(t, Ui.fill());
        box.addView(Ui.small(a, about), Ui.fill());
        AdvancedPage.Flow flow = new AdvancedPage.Flow(a, Ui.dp(a, 8));
        LinearLayout.LayoutParams fp = Ui.fill();
        fp.topMargin = Ui.dp(a, 8);
        box.addView(flow, fp);
        TextView[] cells = new TextView[chips.size()];
        for (int i = 0; i < chips.size(); i++) {
            String value = chips.get(i)[1];
            TextView c = Ui.text(a, chips.get(i)[0], 14, R.color.bn_text, 600);
            c.setGravity(android.view.Gravity.CENTER);
            c.setPadding(Ui.dp(a, 16), Ui.dp(a, 10), Ui.dp(a, 16), Ui.dp(a, 10));
            c.setFocusable(true);
            c.setOnClickListener(v -> { set.accept(value); for (Runnable r : restyle) r.run(); });
            flow.addView(c);
            cells[i] = c;
        }
        restyle.add(() -> {
            String v = own.get();
            AdvancedPage.style(a, cells, chips, v);
            if (NONE.equals(v)) for (TextView c : cells) { c.setBackground(Ui.ripple(a, Ui.round(Ui.col(a, R.color.bn_tint), Ui.dp(a, 12), 0, 0))); c.setTextColor(Ui.col(a, R.color.bn_text)); }
        });
        return box;
    }
}
