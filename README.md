# Xenosaga Episode III — Japanese Restoration

Mod and builder by [CursedTolonos](https://github.com/CursedTolonos) for [Project Zohar](https://github.com/OpokXeno/project-zohar).

**[Download v1.0.0](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases/latest)**

Brings back the Japanese version of the movies, event scenes and places that were changed for the US release of Episode III. English voices and subtitles stay enabled.

Tested on Windows with Project Zohar 0.2.0 and Field Minimap. Every restored movie, event scene and place was played back with and without the mod. I haven't tested a full playthrough. The same source also built an identical mod on Ubuntu 24.04 under WSL.

Mac users: I don't have a Mac to build the mod or play it on. If you try it, please let me know how it went and include your macOS version and chip.

[Setup instructions](#build-and-install) · [Release history](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases) · [Report a problem](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/issues)

**No game assets or game images are provided.** This download includes no screenshots, disc images, cutscenes, audio, models, textures or prebuilt mod. The builder uses your own US and Japanese copies of Xenosaga Episode III. Your game data stays on your PC.

## What it restores

Choose any combination of these parts.

- **Movie pictures.** Ten movies use the Japanese picture under the English voices and subtitles. The hospital movie shows the blood that the US version removed, the finale shows Jin's wounds again, several light and energy flashes are back at their original brightness, and Shion's shower scene uses its original camera framing.
- **Event scenes.** Ten real-time scenes use their Japanese versions. One shows a violent shot that the US version covers with a black screen, another uses a different camera take of Margulis, and others have small differences in a few shots.
- **Blood and scenery.** The original blood on the Dyurandal and in the hospital, the matching save-screen pictures, and one original glow effect.
- **Japanese sound effects** (optional). The hospital movie gets back an impact and two drips that the US mix left out. Two more movies take a few seconds of sound from the Japanese mix where nobody speaks: the energy surge around the Zohar and the sound of running. Clear the option to keep the untouched US audio.
- **Restored mark** (optional). A small "RESTORED" beside EPISODE III on the title screen, so you can see at a glance that the mod is on. Nothing else on the title screen changes. Clear it if another mod changes the title screen, such as a translation.

The Japanese video is copied without re-encoding, so there is no quality loss. The game draws its own English subtitles on top.

## What stays the same

I compared every file of both versions. These differences keep their US presentation because they are translations, not cuts:

- The opening prologue and the end credits, which have Japanese text and the Japanese cast list in the picture.
- Signs, place names, menus, tutorial pictures and the title logo translated into English.
- Japanese voices, and story recaps that the US version shows as text.

A few remaining differences have no visible effect in the game. Know of a change I missed? Please [open an issue](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/issues) and tell me where it happens.

## What you need

- [Project Zohar](https://github.com/OpokXeno/project-zohar/releases) for your operating system.
- Your US copy (SLUS-21389 and SLUS-21417) and your Japanese copy (SLPS-25640 and SLPS-25641), both discs of each. Use your own ISOs or the folder of a converted copy with main.zpk, disc1.zpk and disc2.zpk. Other editions may fail verification.
- About 4 GB of working space, plus about 7 GB for each game you need to convert from ISOs.

If you already play Episode III in Project Zohar, your US game is already converted. Only the two Japanese ISOs are left to choose.

## Choose your builder

All three downloads below build the same v1.0.0 restoration.

**Windows 64-bit**

Download [Episode-III-Builder.exe](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases/latest/download/Episode-III-Builder.exe) and open it. Python is included.

**Linux x86_64**

Download the [Linux builder](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases/latest/download/Episode-III-Builder-Linux-x86_64.tar.gz) and extract it. Open a terminal in the extracted folder and run `./Episode-III-Builder`. If you get a permission error, run `chmod +x Episode-III-Builder` first. You'll need a graphical desktop with X11 or XWayland. Python is included.

**macOS 15 or newer (Apple Silicon and Intel) — untested**

I don't have a Mac to test this on. If you give it a try, please let me know your macOS version, which chip you have and whether it worked. If it stops, tell me where you got stuck.

1. Install the regular universal [Python 3.14 installer for macOS](https://www.python.org/downloads/macos/) with Tk included.
2. Download the [Mac builder](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases/latest/download/Episode-III-Builder-macOS-untested.zip) and extract the whole ZIP. Keep the files together.
3. Double-click `Start.command`. The first launch needs an internet connection to install NumPy in your user Library. The builder window will open once setup finishes.

## Build and install

1. Open the builder for your system as described above.
2. Select the Project Zohar folder containing `zconv` and `zmod` (`zconv.exe` and `zmod.exe` on Windows). On Mac, if the tools are inside the app, select the folder containing the app.
3. Select your US game and your Japanese game. Click **2 ISOs** and pick both discs together, or click **Folder** for a converted copy. If the builder found your installed US game, check the path.
4. Choose a new output file, such as `episode3-restoration.zpk`. Choose any combination of **Movie pictures**, **Event scenes** and **Blood and scenery**. Clear **Japanese sound effects** for untouched US audio, and **Restored mark** to leave the title screen as it is.
5. Click **Build mod**. Once verification finishes, click **Open output folder**. With a converted US copy the build takes a few minutes; each pair of ISOs to convert adds a few more.
6. Close the game. Copy the generated `.zpk` into your Project Zohar user folder under `mods/x3`. Enable **Episode III - Japanese Restoration** in the mod list and start the US game. Keep only one version active.

Disable the mod to go back to the US presentation. If you rebuild, move the previous output first or choose a new filename.

Please share the builder link and keep the generated mod private. If something looks or sounds off, let me know which scene you were in, your Project Zohar version and which options you chose. Please leave game files out of bug reports.

[Release notes and SHA-256 checksums](https://github.com/CursedTolonos/project-zohar-episode-iii-restoration/releases)

## Optional source build

On Windows with Python 3.14 installed, extract the source archive and run `Build.cmd`. It installs the pinned NumPy package in a local virtual environment and opens the builder window.

To build the standalone program yourself, run these commands from the extracted folder in PowerShell.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --clean Episode-III-Builder.spec
```

The executable is written to `dist`. The release downloads are built from this source by GitHub Actions. The builder verifies every file it uses from each game copy against SHA-256 checksums. It checks that every movie keeps its picture count and video stream, and that the English sound only changes where an effect is restored. Then it runs `zmod check` before saving your mod.

For a command-line build, use `python build.py --help`. Omit individual parts with `--skip-movies`, `--skip-events` or `--skip-scenery`. Use `--original-audio` for the untouched US audio and `--no-title-mark` to leave the title screen as it is.

## Follow updates

Select **Watch → Custom → Releases** at the top of this repository to follow this mod. See also my [Episode I Restoration](https://github.com/CursedTolonos/project-zohar-episode-i-restoration), [Episode II Restoration](https://github.com/CursedTolonos/project-zohar-episode-ii-restoration) and the [Field Minimap](https://github.com/CursedTolonos/project-zohar-field-minimap) for all three episodes.
