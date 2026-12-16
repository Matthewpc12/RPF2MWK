<p align="center"><img src="docs/rpf2mwk/logo.png" alt="RPF2MWK" width="160"></p>

# RPF2MWK — Mario Kart World on the Retroid Pocket Flip 2

> Personal, unofficial project. Not affiliated with Nintendo, the Banana Native team or D2N.

RPF2MWK is an Android app that runs **Mario Kart World** offline, tuned for one device: the **Retroid Pocket Flip 2** (Snapdragon 865, Adreno 650, 8 GB of RAM). It is not an emulator: built on **[Banana Native](https://github.com/moceure/BananaNative)**, it runs the game's own code directly on the device's CPU and translates its graphics to Vulkan. It started as a fork of D2N, with its online part removed.

> [!IMPORTANT]
> - **Tested only on the Retroid Pocket Flip 2.** It may run on other Snapdragon 865 / 870 devices, but nothing else has been tested.
> - **Made for Mario Kart World only.** It is not meant for Mario Kart 8 Deluxe or any other game.
> - **Offline only.** There is no online play.
> - **No game files are included.** You need your own dump of the game.

## 📊 Performance on the Retroid Pocket Flip 2

Measured with Turnip v27.0.0-R3, the game at 1280x720, Graphics page on Ultra:

| | |
|---|---|
| Races | **about 37-44 fps**, up to 50 alone on a track |
| Menus | 60 fps |
| CPU time per frame (recording the frame's draws) | about 7-13 ms at 1,500-1,800 draws, down from 16-17 ms in D2N |
| GPU time per frame | about 19-23 ms: the GPU is the limit |
| Game speed | always full speed: below 60 fps the game catches up instead of running in slow motion |

GPU drivers compared on the same race:

| Driver | Result |
|---|---|
| **Turnip v27.0.0-R3** | **best: recommended** |
| TurnipZ 0.3.0 | the same GPU time, about 50% more CPU time |
| TurnipZ v0.5.0 | 19-25 fps, graphics glitches on loading screens |
| The phone's own Qualcomm driver | cannot run the game (it offers Vulkan 1.1 only) |

## ⚙️ Settings

Per-game settings (hold the game's tile, or the in-game menu):

| Setting | What it does |
|---|---|
| **Graphics** page | Lighter versions of the game's own quality tables, made from your dump when you prepare it. Six groups, each at Game's own, Lite, Low or Ultra: graphics detail (shadows, textures, draw distance, grass), model detail, polygons in busy scenes, far detail, VFX detail and racers detail. Karts, items, coins, boost panels and the track itself are never cut. |
| **Snapdragon 865 tuning** | Anisotropic filtering at most 2x and slightly softer textures, to save GPU memory bandwidth. Auto turns it on on a Snapdragon 865 / 870. |
| **Load cache** | Copies game files from an SD card to internal storage as they load, so later loads read from there. On by default when the game is on an SD card. It uses up to 4 GB and keeps 4 GB of the phone's storage free. |
| **GPU drawing mode (Turnip)** (Advanced) | Automatic, Tiles or Direct to memory. One mode may be faster on some tracks; Automatic is the driver's own choice. |

## 👍 Ups

- About 35-40% less CPU time per draw than D2N, so busy races hold their frame rate better.
- The game keeps its real speed at any frame rate.
- Faster loading from an SD card once the load cache is filled: the Flip 2's SD card reads about 1 MB/s of small random reads, against 14-65 MB/s for internal storage.
- One app for one game and one device: nothing to set up beyond the driver and Prepare.
- No online code, no accounts, no network services.

## 👎 Downs

- **The GPU is the limit**: 30-45 fps in races, not 60. Lowering the Graphics page helps, but the game's resolution is already the lowest the app offers (1280x720).
- **Free roam**: one test build crashed and once rebooted the device on entering free roam. The suspected cause (a cap on dynamic lights) was removed; this is not confirmed fixed yet.
- **Prepare takes a while** the first time, and again after an app update that changes the Graphics table.
- **8 GB of RAM is tight**: the game uses about 3.5 GB, and long sessions are untested.
- The load cache takes up to 4 GB of internal storage.
- No online play, and it is not meant for Mario Kart 8 Deluxe.

## 🔑 Requirements

1. **A Retroid Pocket Flip 2** (the only tested device).
2. **Your own dump of Mario Kart World**, from your own console: a dump folder (`base/`, `updates/<version>/`, each with `exefs/` and `romfs/`) or a `.nup` package. RPF2MWK does not provide game files or keys, and does not help to get them.
3. **[Turnip v27.0.0-R3](https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/tag/v40)**, installed in the app.

## 📥 Install

1. Download the APK from [Releases](../../releases), or build it (see [android/README.md](android/README.md)), and install it.
2. Install the Turnip driver and select it for the game.
3. Add your game and let the app **prepare** it once.
4. Open the **Graphics** page: start with Lite, move to Low or Ultra on the busiest tracks.
5. Play.

## 📜 Credits and license

- **[Banana Native](https://github.com/moceure/BananaNative)** by moceure and its contributors: the core that runs the game on Android. Its original README is kept in [README.banana-native.md](README.banana-native.md).
- Forked from **D2N** by Dmr77680.

Licensed under **GPL-3.0-or-later**, like Banana Native (see [LICENSE](LICENSE) and [android/NOTICE.md](android/NOTICE.md)). The complete source code is in this repository. Mario Kart World and Nintendo Switch 2 are trademarks of Nintendo; no game files are distributed here.
