<p align="center"><img src="docs/rpf2mwk/logo.png" alt="RPF2MWK" width="160"></p>

# RPF2MWK — Mario Kart World on the Retroid Pocket Flip 2

> Personal, unofficial project. Not affiliated with Nintendo, the Banana Native team or D2N.

RPF2MWK is an Android app that runs **Mario Kart World** offline, tuned for one device: the **Retroid Pocket Flip 2** (Snapdragon 865, Adreno 650, 8 GB of RAM). It is not an emulator: built on **[Banana Native](https://github.com/moceure/BananaNative)**, it runs the game's own code directly on the device's CPU and translates its graphics to Vulkan. It started as a fork of D2N, with its online part removed.

> [!IMPORTANT]
> - **Tested only on the Retroid Pocket Flip 2.** In theory it can run on other Android devices with a Snapdragon chip and 8 GB of RAM or more, but none has been tested. The **Retroid Pocket 5** has the same chip and memory, so it will most likely run the same way.
> - **Made for Mario Kart World only.** It is not meant for Mario Kart 8 Deluxe or any other game.
> - **Offline only.** There is no online play.
> - **No game files are included.** You need your own dump of the game.

## 📊 Performance on the Retroid Pocket Flip 2

With Turnip v27.0.0-R3:

| | |
|---|---|
| Races on **Ultra performance** (1024x576) | **30-50 fps, stable** |
| Races on **Performance** (1280x720) | about 37-44 fps, up to 50 alone on a track (measured before 1.0.5's stronger cuts) |
| Menus | 60 fps |
| CPU time per frame (recording the frame's draws) | about 7-13 ms at 1,500-1,800 draws, down from 16-17 ms in D2N |
| GPU time per frame (Performance) | about 19-23 ms: the GPU is the limit |
| Game speed | always full speed: below 60 fps the game catches up instead of running in slow motion |

GPU drivers compared on the same race:

| Driver | Result |
|---|---|
| **Turnip v27.0.0-R3** | **best: recommended** |
| TurnipZ 0.3.0 | the same GPU time, about 50% more CPU time |
| TurnipZ v0.5.0 | 19-25 fps, graphics glitches on loading screens |
| The phone's own Qualcomm driver | cannot run the game (it offers Vulkan 1.1 only) |

## 🆕 New in 1.1.4

- **Android 12 fix:** on Android 12 the game ran with sound but a black screen on every GPU driver, and the graphics self-test failed. The app checked the version of Android's Vulkan loader (1.1 on Android 12) instead of the GPU driver's own. Fixed in the Android 12 download, though it is still untested on a real Android 12 device.
- **Load cache size** (Game settings): choose how big the SD card load cache may get, from 512 MB to 16 GB (4 GB by default). The settings row shows how much it holds now, and a cache over the size is trimmed at the next start.
- Everything from the 1.1.3 preview, below.

### From 1.1.3 (preview)

- **Post effects** switch (beta) on the Graphics page: turning it Off removes the game's screen blur and glow for a little more GPU headroom. It is a test switch, but it can help on the busiest tracks.
- A built-in list of about 2,000 of the game's shaders is prepared ahead of time, so fewer shaders are built for the first time in the middle of a race.
- Launch commands from other apps (save folder, GPU driver, Prepare) are refused unless **Settings › Help › ADB control** is on.
- The load cache only ever deletes its own folders.

## ⚙️ Settings

Hold the game's tile (or open the in-game menu) for its settings; the app's own Settings page keeps only what is not about the game (controls, display, storage, updates). The game's settings come in three levels:

**⭐ General**: what most players need.

| Setting | What it does |
|---|---|
| **GPU driver** | Pick Turnip v27.0.0-R3 here. |
| **Resolution** | The game runs at 1280x720, the lowest the app offers. |
| **Graphics quality** | One choice for the whole game, each level clearly lighter than the one before: **Default** (the game as made), **Balanced** (close to the game's look), **Low**, **Performance** (draw distance, models, grass and shadows cut hard), or **Ultra performance**, as far as the game allows: shadows, grass and kart lights nearly gone, the simplest models until very close, little scenery and effects, smaller textures without anisotropic filtering, and a lower resolution (1024x576). |
| **Frame rate cap** | The highest frame rate the game may run at. |
| **Prepare again** | Remakes the game's files from your dump. Needed after an app update that changes the graphics settings: the app tells you once, and until then the game starts with its own graphics. Saves and shaders are kept. |
| **Load cache** | Copies game files from an SD card to internal storage as they load, so later loads read from there. On by default when the game is on an SD card; uses up to 4 GB (change it with **Load cache size**, 512 MB-16 GB) and keeps 4 GB of the phone's storage free. |

**What each Graphics quality level cuts** (×0.5 = half the game's own distance; +1 = one model level simpler; Default is the game as made):

| Part | Balanced | Low | Performance | Ultra performance |
|---|---|---|---|---|
| Textures | ×0.85 | ×0.6 | ×0.35 | ×0.1, one size smaller, no anisotropic filtering |
| Scenery, crowds and people shown | ×0.9 | ×0.7 | ×0.4 | ×0.05 |
| Shadows (every object and kart) | ×0.85 | ×0.6 | ×0.3 | ×0.05, almost none |
| Kart lights | ×0.85 | ×0.6 | ×0.3 | ×0.05 |
| Grass | ×0.85 | ×0.6 | ×0.3 | ×0.05, almost none |
| Trees and bushes shown | ×0.9 | ×0.7 | ×0.45 | ×0.15 |
| Scenery models | ×0.85 | ×0.6 | ×0.3, +1 | ×0.05, +3 |
| Trees' models (stay 3D up close) | ×0.85 | ×0.6 | ×0.35, +1 | ×0.3, +1 |
| Busy scenes: simpler scenery | ×0.9 | ×0.7, +1 in the heaviest | ×0.45, +1 | ×0.15, +3 |
| Background traffic | ×0.9 | ×0.7 | ×0.4 | ×0.1 |
| Far scenery and horizon | ×0.9 | ×0.7 | ×0.4 | ×0.1 |
| Effects and ambient effects | ×0.85 | ×0.6 | ×0.3 | ×0.05 |
| Karts and drivers: models / textures | ×0.9 / ×0.85 | ×0.75 / ×0.6 | ×0.5 / ×0.35 | ×0.3 / ×0.1 |
| Resolution | 1280x720 | 1280x720 | 1280x720 | 1024x576 |

Never cut at any level: the track, items, item boxes, coins, boost panels, gates, enemies, and how far away karts show. The game's own light limits are never lowered either: cutting them crashed the game.

**🎨 Advanced**: safe tweaks to the picture and the frame rate.

| Setting | What it does |
|---|---|
| **Graphics** page | Graphics quality for each part on its own, each at Default, Balanced, Low, Performance or Ultra performance: textures and scenery, shadows and lights, grass and foliage, model detail, polygons in busy scenes, far detail, effects and racers. It also has the **Snapdragon 865 tuning**: anisotropic filtering at most 2x and slightly softer textures, to save GPU memory bandwidth (Auto turns it on on a Snapdragon 865 / 870). |
| **Post effects** (Graphics page, **beta**) | Off skips the screen blur and the glow the game draws over the picture: a sharper picture and about 0.5-0.7 ms less GPU work a frame. New in 1.1.3 and still being tested: try it, and turn it back On if something looks wrong. Takes effect from the next start. |
| **Upscaler**, **Full game speed**, **Dynamic resolution**, **Frame generation** | The picture's scaling and sharpness; the game keeps its real speed below 60 fps; and the rest of the speed options. |
| **RAM saver**, **RAM saver: Ultra** | Keep textures and shaders in a file instead of RAM, and with Ultra leave out the two finest texture levels. Both are on by default on 8 GB devices; turn Ultra off for sharper textures if the game stays stable. |

**🧪 Skilled**: hidden until you open it. Change these only if you know what they do: they can make the game crash, run hotter or look wrong.

| Setting | What it does |
|---|---|
| **GPU at full speed**, **Keep GPU clock up** | More speed, more heat. |
| **Use fast cores**, shader and render-pass switches | For troubleshooting. |
| **ADB control** (Settings › Help) | Lets a computer start the game, pick a save folder or a GPU driver over adb. Off by default; leave it off unless you are testing. |
| **Advanced switches** | Every switch the app has, including the **GPU drawing mode (Turnip)**: Automatic, Tiles or Direct to memory. |

## 👍 Ups

- About 35-40% less CPU time per draw than D2N, so busy races hold their frame rate better.
- The game keeps its real speed at any frame rate.
- Faster loading from an SD card once the load cache is filled: the Flip 2's SD card reads about 1 MB/s of small random reads, against 14-65 MB/s for internal storage.
- One app for one game and one device: nothing to set up beyond the driver and Prepare.
- No online code, no accounts, no network services.

## 👎 Downs

- **The GPU is the limit**: 30-50 fps in races, not 60. Lighter graphics settings help; Ultra performance holds 30-50 fps. A lower resolution (Ultra performance's 1024x576) gave no gain when it was measured on the Retroid Pocket 5, whose GPU is limited by the number of draws more than by pixels.
- **Known issue: level-of-detail on Performance and Ultra performance.** These levels cut the game's detail distances hard, so scenery, trees and objects can pop in late, switch to simpler models close to the camera, or look flat or missing. Use Balanced or Low if it bothers you.
- **Lights are not cut**: lowering the game's light limits crashed it (at start, or when the karts loaded), so 1.0.9 leaves them as the game made them; Ultra performance cuts shadows and kart lights instead.
- **Prepare takes a while** the first time, and again after an app update that changes the Graphics table.
- **8 GB of RAM is tight**: the game uses about 3.5 GB, and long sessions are untested.
- The load cache takes up to 4 GB of internal storage.
- No online play, and it is not meant for Mario Kart 8 Deluxe.

## 🔑 Requirements

1. **A Retroid Pocket Flip 2**, the only tested device. The Retroid Pocket 5 (same specs) most likely works too; other Snapdragon devices with 8 GB of RAM or more may work, untested.
2. **Your own dump of Mario Kart World**, from your own console: a dump folder (`base/`, `updates/<version>/`, each with `exefs/` and `romfs/`) or a `.nup` package. RPF2MWK does not provide game files or keys, and does not help to get them.
3. **[Turnip v27.0.0-R3](https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/tag/v40)**, installed in the app.

## 📥 Install

1. Download the APK from [Releases](https://github.com/Matthewpc12/RPF2MWK/releases), or build it (see [android/README.md](android/README.md)), and install it.
2. Install the Turnip driver and select it for the game.
3. Add your game and let the app **prepare** it once.
4. In **General › Graphics quality**, start with Balanced; pick Low or Performance if the busiest tracks drop too much, or Ultra performance for the steadiest frame rate (30-50 fps).
5. Play.

## 📜 Credits and license

- **[Banana Native](https://github.com/moceure/BananaNative)** by moceure and its contributors: the core that runs the game on Android. Its original README is kept in [README.banana-native.md](README.banana-native.md).
- Forked from **D2N** by Dmr77680.

Licensed under **GPL-3.0-or-later**, like Banana Native (see [LICENSE](LICENSE) and [android/NOTICE.md](android/NOTICE.md)). The complete source code is in this repository. Mario Kart World and Nintendo Switch 2 are trademarks of Nintendo; no game files are distributed here.
