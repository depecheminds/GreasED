<p align="center"><img src="assets/greased.png" width="96" alt="GreasED logo"></p>

# GreasED

*[Version française](README.md)*

**The graphical interface for [Greaseweazle](https://github.com/keirf/greaseweazle), in English and French** — by Emmanuel D.

Back up, rewrite, duplicate, check and troubleshoot floppy disks from vintage computers and music
instruments, **without typing a single command**. And when something fails, **GreasED explains why and
what to try**, in plain words.

- 🧭 **For beginners**: pick your machine, GreasED picks the right format and explains each step in
  plain words. A home screen simply asks “What would you like to do?”.
- 🗄️ **For collectors**: `.scp` flux archive and emulator image from a single read, reports with
  checksums, disk series, duplication verified track by track.
- 🛟 **When things go wrong**: every Greaseweazle error message is translated, with its possible causes
  and what to try, from the simplest fix to the most involved; drive health check, tools to troubleshoot
  the mechanics, help finding the right wiring, sheets drawn from the official FAQ and from forums.
- 🎹 **For musicians**: Akai, Ensoniq, E-mu, General Music… and images ready for Gotek.
- 🔍 **Always transparent**: the exact `gw` command is shown before each operation, and the raw
  Greaseweazle output stays available. Nothing irreversible without your confirmation.

Windows (ready to use) · Linux and macOS from source · free and open source.

<p align="center"><img src="docs/captures/en/10-accueil.jpg" width="720" alt="GreasED home screen: six tasks, status display and detected drives"></p>

New “floppy disk” look since version 0.22: charcoal shell, cream label, orange shutter, and an
LCD-style **status display** that always shows the selected drive, the device state and the
progress of the current operation.

## New in version 0.25

Version 0.25 organises GreasED **by object**: your disks and images on one side, your hardware on the other.
It was tested on real hardware, including two TEAC FD-55GFR drives set up differently and an Apple //c.

- 🧭 **A left bar organised by object**: “Disks and images” (Read, Write, Convert, My collection) and
  “Hardware” (Drives, Greaseweazle). Each function has a single name and a single place, and a **colour
  icon**, the same everywhere.
- 💽 **The Drives page**: data sheets and inventory, labels, connected drives, “Drive not found?”, health
  check, troubleshooting tools and head cleaning, all in one place. The Greaseweazle board and its firmware
  have their own page.
- ⏱️ **Dual speed of 5¼" high-density drives**: a 1.2 MB drive should spin at 300 rpm for double-density
  disks (PC 360 KB, Apple II…) and at 360 for 1.2 MB disks. The health check verifies it by itself, GreasED
  remembers it, and Read and Write then set the right speed (density signal, `--densel`). A drive set to a
  fixed 360 rpm is reported, with what to do, and GreasED warns you before writing a double-density disk on it.
- 🏷️ **A label to identify each drive**: in “My drives” you enter the model (picked from the drive database
  or described by you); GreasED turns it into a label to print and stick on the drive, with its
  specifications (size, densities, tracks, sides, speed), the measurements taken (measured speed, dual speed,
  health check and its date) and the formats it has actually written. One label per real drive, to reprint
  when new measurements come in.
- 📋 **“All my drives”**: a
  list of all your drives, connected or not, with the number of reads since the last cleaning and “Wrong
  measurements?” to erase measurements recorded by mistake.
- 🤝 **Share my results**: what your drives have actually read and written, ready to share; only the model
  is sent. These reports feed the [compatibility table](docs/compatibility.md).
- 🧽 **Protect your drives from mouldy disks**: a daily reminder before the first read, and a cleaning tip
  after a very bad read (except for a disk that looks copy-protected).
- 🧪 **Apple II and Commodore 64 test disks**: *Write a disk* → “Make a test image…” now also offers the
  Apple II 5¼" (DOS 3.3 and ProDOS) and the C64 (1541 drive). The disk is empty; the original computer lists
  it (`CATALOG` on Apple II, `LOAD"$",8` on C64), which proves it reads back what the PC drive wrote. It does
  not boot: it contains no Apple or Commodore software.
- 💿 **Commercial originals**: a box in *Read a disk* keeps the flux archive with its copy protections and
  checks that the disk is write-protected before reading it. Copy protections are explained in
  *Understanding the terms*.
- 🔁 **Recover more sectors**: *Convert* → “Try several settings…” decodes a `.scp` archive again with
  several Greaseweazle settings and keeps the most complete image, without spinning the disk again.
- 🧰 **Which tool?**: in *Log and help*, every tool sorted by problem, with where to find it, what it needs
  and whether it writes to the disk.
- 📤 **Export My collection** as a web page or a spreadsheet (CSV).
- 🍎 **.2mg images** (Apple II, IIGS) written directly, on their own or inside a .zip, never modifying the
  original. 800 KB 3½" disks have their own entry, "Apple II, IIGS" → "ProDOS 3½" — 800 KB (Apple IIGS,
  UniDisk 3.5)". **Tried**: Apple II DeskTop boots on a real Apple //c.
- 💾 **40-track Apple II disks**: double step kept for batch writing and copying, shown before writing; new
  "Does the drive write?" tool.
- ✨ **Clearer interface**: the steps follow the same order from one page to the next, every setting comes before
  the buttons that use it, and nothing is cut off on a 1240 px screen.

## New in version 0.24

Version 0.24 also includes everything planned for 0.23, which was not released on its own. **If you
come from 0.22, everything below is new to you.** It was tested on real hardware, drive by drive:
5¼" TEAC FD-55GFR, Toshiba FDD 5623A0K and Tandon TM50-1, 3½" Sony MPF920, Mitsumi D359M3 and
Panasonic JU-256A.

- 🩺 **Live health check**: quick (1 minute) or full (2 minutes). Each step plays out on a drawing of your
  disk (5¼", 3½" or 3"), with “What to do?” when a step is orange or red. It is no longer fooled by a
  single-sided drive, an impossible speed or two drives disturbing each other on the cable.
  [Details](#-understand-and-care-for-your-drive)
- 💽 **My drives and the drive database**: type your drive's model (“FD-55GFR”, “MPF920”…) and GreasED
  shows its datasheet with its source, and fills in the settings. Nothing is made up: what is not
  documented is shown as such. The bench test results are in the datasheets.
- 🗂️ **My collection**: all your images in one place, even on a NAS, the machine guessed from the file
  itself, and written to a disk in a few clicks.
- 📥 **File in my collection**: after a read, one click copies the archive, the image and the report into
  the right platform folder, with a verified copy. GreasED follows the way you organise things (a
  “10_Plateforme” container folder, an “Image\Originaux” subfolder, names with hyphens) and ignores the
  NAS system folders (`#recycle`, `@eaDir`…).
- 🧪 **Test images**: *Write a disk* → “Make a test image…” creates a PC disk (160 KB to 1.44 MB) or an
  Apple IIGS disk (800 KB) where **every sector carries its own address**. Use it to check that a drive
  really writes, or to compare two drives, without needing an original disk. Before writing, the size of
  an image is also compared with what the chosen format expects.
- 🍏 **Mac and Apple IIGS disks (800 KB)**: their encoding (Apple GCR) works poorly on many PC drives. On
  our bench, the Mitsumi D359M3 wrote all 160 tracks; a 2008 Sony MPF920 and a Panasonic JU-256A failed.
  When verification fails on this format, the help says so and suggests what to try.
- 🔌 **Drives found more reliably**: a drive set to another address (A/B or 0/1/2) is found on its own,
  “Is this still the …?” when a drive has been swapped, a wrong head step spotted within the first tracks
  of a read.
- 🛠️ **Fixes**: no more freeze when a write starts, destination folder created on request, “What's new?”
  can be read again at any time (button in *Log and help*).

<p align="center"><img src="docs/captures/en/15-image-test.jpg" width="640" alt="Write a disk: “Make a test image” window, PC formats 180 KB to 1.44 MB and Apple IIGS 800 KB"></p>

<p align="center"><img src="docs/captures/en/16-ranger.jpg" width="640" alt="File in my collection: platform suggested from the machine, Image/Originaux subfolder, preview of the copied files"></p>

## Who is it for?

- **Vintage computer enthusiasts**: back up Amiga, Atari ST, Commodore 64, Apple II, Amstrad,
  BBC Micro, MSX, Macintosh, PC… disks before they become unreadable, rewrite them, or create
  images for emulators.
- **Musicians** who still own a floppy-based sampler, drum machine or synth: Akai (S900, S950,
  S1000, MPC60, MPC2000), Ensoniq (EPS, ASR-10, Mirage), E-mu SP-1200, General Music,
  Sequential… GreasED lets you **back up** your sound and sequence disks to your computer,
  **make new disks** from those backups, and create **Gotek images** (the USB-stick floppy
  emulator that replaces the original drive). The music formats are new: your feedback is
  very welcome.

You need a **Greaseweazle** USB device and a **PC floppy drive** (3½" or 5¼" depending on your
disks). The software is free, for Windows.

<p align="center"><img src="docs/captures/en/poster.jpg" width="460" alt="GreasED: floppy disks from vintage computers and music instruments"></p>

## Quick guide for musicians

**What you need:** a Greaseweazle USB device, a **PC 3½" floppy drive** (a 1.44 MB drive also reads
the double-density disks of the Akai S900/S950, Ensoniq EPS…), the ribbon cable supplied, and
GreasED on a Windows PC.

1. **Back up a disk**: *Read a disk* page → “Original computer”: *Music instruments* → choose
   your machine. GreasED suggests the right file type (`.img` for most, `.hfe` for the SP-1200).
   For formats that have been little tested, it also keeps a full `.scp` copy, just in case.
2. **Prepare for a Gotek**: tick “Name for a Gotek” if your Gotek has its original firmware
   (files `DSKA0000`, `DSKA0001`…), then copy the files to the USB stick. With FlashFloppy, keep
   your own names.
3. **Make a new disk**: *Write a disk* page: choose the image, insert a disk of the right density,
   confirm. The disk is read back to check it.
4. **Save time**: “★ My settings” saves your combination (for example “Akai S950 to Gotek”) so you
   can apply it again in one click.

A doubt, a failure, a success? The **“✉ Report a result”** button: every report helps improve
support for instruments.

## The story behind GreasED

It all started with an excellent tool, Greaseweazle, and a command line.

That was fine for me. But every time a friend asked how to save their floppy disks, it turned
into a lecture: which profile, which option, why this error… The front ends I found didn't fit
their needs, and they were almost always in English only. Some of my French friends really don't
get along with English, especially technical English.

So I wanted to make this wonderful tool **accessible to everyone**: an interface that guides you
step by step, explains every choice in plain words, translates error messages and suggests fixes.
And never erases anything without warning.

French first, of course. Then English, when enthusiasts across the Atlantic became interested.
Then came the musicians and their samplers.

GreasED doesn't replace Greaseweazle: it's a **way in**. All the technical credit goes to Keir
Fraser, its author.

— Emmanuel

## A guided path, step by step

![Guided format choice: original computer, format, explanation card](docs/captures/en/0-choix-guide.jpg)

- **Start from what you know: the computer.** No need to know what an `apple2.appledos.140`
  profile is: choose “Apple II”, then “DOS 3.3 — 140 KB”.
- **A card explains each format**: matching machines (precise models: Macintosh 128K/512K,
  1040 ST, MSX2, Pentagon…), disk type (3½" or 5¼", density, sides), exact layout (sectors,
  encoding, bit rate, capacity, taken from Greaseweazle's official definitions), tips to recognise
  it and the suggested file type. The 140 profiles of Greaseweazle 1.23 are grouped into 20 machine
  families.
- **Safe defaults.** If unsure, “I don't know — universal copy” produces a `.scp` flux archive that
  keeps everything and can be converted later.
- **The right file type is suggested automatically** from the format; when writing, the format is
  preselected from the chosen image.
- **Detailed explanations are one click away** (ⓘ) without cluttering the page.
- **The action button is always visible** in a fixed bar at the bottom of each page, with a
  summary of the current choices.
- **A summary before every operation**: what will happen, the expected result and the exact
  command. Writing, erasing and firmware updates require a double confirmation.
- **A live “disk view”**: each side is a disk and each track a ring that changes colour while
  reading or writing (green: read, yellow: re-read, orange: incomplete, red: unreadable, blue:
  written), with the head arm following the current track.
- **“What next?”**: after a read, one click opens the folder, converts the file or writes it to
  another disk.
- **Errors are translated and explained**: “No Index”, “Track 0 not found”… come with possible
  causes and things to check.

When the wiring is the problem, a picture is worth a thousand words:

![Connecting a drive to a ribbon cable with a twist](docs/captures/6-schema-branchement.png)

## Download (Windows)

**[Releases](../../releases)** page → file `GreasED-vX.Y.Z-windows.zip`.

1. Extract **the whole** zip.
2. Run `GreasED.exe`.

Python is not needed and the Greaseweazle 1.23 tools are included. Windows SmartScreen may warn
on first launch (unsigned program): “More info” → “Run anyway”.

**Windows versions**: Windows 10 and 11, nothing else to install. Windows 8.1: **a user got it
working** (GreasED 0.25 and Greaseweazle 4.1, late December 2026), but we have not tried it ourselves;
install the Greaseweazle driver with Zadig first (see the “Software Installation” page
of the Greaseweazle wiki). Windows 7 and Windows 8 (without the .1) are not supported.

Each release note gives the **SHA-256 checksum** of the zip and of `GreasED.exe`, so you can check
the download is intact: `Get-FileHash .\GreasED-vX.Y.Z-windows.zip -Algorithm SHA256` (PowerShell).

### Updating

- At startup, at most once a day, GreasED checks whether a new version of GreasED (in
  [UpdatED](https://github.com/depecheminds/UpdatED), the public release repository) or of the Greaseweazle
  tools exists, and shows it in a banner. You can also check yourself: *Greaseweazle* page → “Check for
  updates”, or turn the automatic check off on the same page. **Nothing is installed without your consent.**
- **One-click update** (`GreasED.exe`): “Install” downloads the new version, checks its **signature**
  (Ed25519), size and SHA-256 checksum, then GreasED closes, replaces its files and restarts. The old version
  is kept in the `.ancienne-version` folder; your settings, logs and disks are not touched. If the GreasED
  folder is write-protected (Program Files), the banner offers the download instead.
- Or by hand: download the zip, extract it **into a new folder**, and run the new
  `GreasED.exe`. Your settings are kept, because they are stored separately
  (`%APPDATA%\GreasED\reglages.json`): drives and their names, collection folder, saved settings, drive
  datasheets you created. Once you have tried the new version, the old folder can be deleted.
- The Greaseweazle **firmware** is updated separately: *Check the setup* offers it when the tools come with
  a newer version, and the *Greaseweazle* page → “Update the firmware…” does it on request. GreasED explains the
  risks and always asks for confirmation first.

## Features

### 🩺 Understand and care for your drive

- **Live drive health check** (new in 0.24): choose the drive and its disk type, then a **quick** (1 minute)
  or **full** (2 minutes: 20 revolutions of speed measurement, three head round trips, five tracks read per
  side) check. Nothing is written. Each step plays out on a drawing of the disk (5¼", 3½" or 3", flippy or
  not): index hole lighting up at each turn, head following the requested track, write protection, and the
  **regularity of the signal** read by each head (sharp peaks for a recording, a flat hump for noise).
  Result in **green / orange / red**; a failing step opens with **“What to do?”** and concrete actions. The
  report copies in one click, and the latest result stays visible under the drive.

  <p align="center"><img src="docs/captures/en/13-bilan-direct.jpg" width="640" alt="Live health check: 5¼ disk drawing, five steps, “What to do?” for a head that reads only noise"></p>

  The check is not easily fooled: a **single-sided** drive or a disk written on one side only (Apple II,
  Commodore) is not reported as “broken”; an **impossible speed** (disturbed index signal) or **two drives
  interfering on the same cable** are reported instead of being shown as a speed; a 40-track drive is never
  pushed against its stop.
- **My drives** (new in 0.24): what GreasED has measured and what you know about each drive, in one place —
  model name, disk type, 40 or 80 tracks, single or double-sided. Some things cannot be measured (a
  double-density 5¼" drive spins like a 3½"): your answers are then used everywhere, and each drive's icon
  follows. Open it from the left-hand menu, or with “＋ Set the model” under a drive whose model is not
  known yet.
- **Drive database** (new in 0.24): type your drive's model (“FD-55GFR”, “MPF920”, “TM100-1”…) and GreasED shows
  its **datasheet**, inside the application (typing “Sony” or “Teac” is enough to list the known models) —
  format, tracks, sides, densities, speed, head step time, quirks (fixed select, jumpers, single-sided) — with
  its **source** (datasheet or manual). One click fills in your settings. The database covers the most common
  drives, and **everyone can enrich it**: complete or correct a datasheet, or create one for a missing model
  (your values take precedence over the database). The manufacturer step time is also shown next to the head speed setting.
  Database rule: nothing made up, every value comes from a source; what is not documented is said so.

  <p align="center"><img src="docs/captures/en/14-mes-lecteurs.jpg" width="560" alt="My drives: name, disk type, tracks and sides for each drive"></p>

- **Check the setup**: six checks with green / orange / red lights — `gw` tools, device connected,
  firmware, drive rotation (speed compared with 300 and 360 rpm), head movement, reading one track
  (nothing is written). If the head does not find track 0, the check tries again with a slower head.
  Reachable from the home screen (“Check the setup” card); if the home screen is turned off, this page
  opens at startup until a full check has succeeded.
- **Solutions and a diagram when something fails**: each failed check lists things to check, with
  a **connection diagram** (ribbon with a twist, A and B connectors, pin 1, power). If the drive
  does not answer as A, GreasED tries B (and vice versa).
- **Detected drives, always visible**: the check also looks for other drives on the same cable;
  each drive found is shown in the left column with a badge (3½" / 5¼" / 3", SD / DD / HD) and its
  speed. One click selects it on every page.
- **One-click firmware update** from the check page when a new version is reported.
- **Write-protect padlock** in “Detected drives”: disk write-protected or not (`gw pin get 28`),
  re-read automatically when opening “Write a disk”, when choosing a drive and before each write
  (a protected disk is flagged before the confirmations), or with one click on the padlock.
- **Drive troubleshooting tools** (Drives page, no writing): exercise the head, sweep the full range, long
  speed measurement, quick surface test of both heads, head step speed (`gw delays --step`).
- **Live troubleshooting view**: during these tests, the disk view shows what is happening — the
  disk spins at the measured speed (index hole flashing on each turn, steadiness curve), the head
  moves to the requested track and turns green or red depending on the drive's answer.
- ***Find my drive***: tries each address (A, B, then 0 to 3), shows where the drive responds and
  whether the disk spins, then explains the wiring (cable with or without twist, DS0/DS1 jumper,
  power).
- ***Disk or drive?***: compares the signal of the problem disk with a reference disk read in the
  same drive, to tell which one to suspect.
- **Troubleshooting sheets built from experience**: besides the official FAQ, GreasED recognises the
  problems users actually hit on forums — write-enable jumper, HD disk written in double density,
  device dropping out when the drive spins up, Mac disks poorly read by some PC drives, DSK images
  that cannot be written, busy port on Linux… Always presented as leads, never as a certain diagnosis.
- **Checks before every operation**: the summary flags what is likely to fail, based on what
  GreasED knows about the drive — a 40-track format in a 1.2 MB drive (set head step to 2), a 5¼"
  disk chosen on a drive measured as 3½" (or the reverse). Hints only, never a block.
- **Safe stop**: after a stop, the device is returned to idle automatically.

### 🗂️ My collection (new in 0.24)

- **All your images in one place**, even on a NAS: GreasED scans your collection folder once (one
  subfolder per platform), also reads what is inside `.zip` files, then search is instant. Formats
  Greaseweazle cannot write are greyed out, with the reason.
- **The machine guessed from the file itself** (extension, size, header: a 140 KB `.dsk` is Apple II, an
  “EXTENDED CPC DSK” `.dsk` is Amstrad…), marked “probable” when several machines remain possible, left
  blank when it cannot be decided. An image filed in another machine's folder is flagged in orange. A
  “10_Plateforme” or “Platforms” folder is never taken for a platform: its subfolders are.
- **Write to a disk in a few clicks** from the list. For the Apple II, GreasED reads from the image
  whether a `.dsk` is in DOS 3.3 or ProDOS order, so the written disk boots.
- **File a disk you have read**: one click copies the archive, image and report to
  `<collection>\<platform>\Image\Originaux\<title>`, with a verified copy (SHA-256). Nothing in your
  collection is ever renamed, moved or overwritten.
- If the NAS refuses your credentials (for example on a PC joined to a company or university domain),
  GreasED explains why and suggests the drive letter already mapped to the share.

### 💾 Back up your disks

- **Format choice by machine**: choose the original computer (PC, Amiga, Atari ST, C64, Mac,
  Apple II, MSX, Thomson, BBC, Spectrum…), then the format.
- **Read a disk**: guided choice of drive, format profile and image type, date in the file name,
  **disk series** numbered -001, -002… with “next disk”, never overwrites an existing file.
- **Examine the disk** (Read page): in a few seconds, GreasED reads only a few tracks, guesses the
  format, shows the content when possible and offers to use it for reading. Nothing is saved.
- **Archive mode**: a single read produces both the `.scp` flux archive (preservation) and the
  emulator image (`.adf`, `.st`, `.img`…), made from the archive. Since 0.22, the archive records
  **the signal actually read**, copy protection and doubtful sectors included. Archives made with a
  chosen format by an earlier version held only the decoded sectors: re-read those disks. GreasED
  warns when an image holds only sectors marked as unreadable.
- **Read report** (`_rapport.txt`): date, drive, format, result, track map, commands and CRC32 /
  MD5 / SHA-1 checksums of each file.
- **Sector-by-sector map**: at the end of a read, each track on the disk view is split into its
  sectors; missing sectors show in red, and hovering over a track shows its details. The drawing
  looks like the disk (5¼", 3½" or 3"). The read report lists the missing sectors.
- **Alert during a read** if the signal collapses (head clogging on a mouldy disk): better to stop
  early than damage the head and the next disks.
- **Measured disk type**: density (SD, DD, HD) from the magnetic signal, sides and tracks, 3½" /
  5¼" / 3" size when it can be deduced. The exact drive model cannot be known.
- **Content identification**: after a read or conversion, GreasED looks inside the image (boot
  sector, FAT12 or AmigaDOS file system) and reports the probable machine and the first files
  (e.g. “probably Atari ST — .PRG files, AUTO folder”). If the chosen format does not match, it
  offers to create the image in the right format.
- **Guess the format of a `.scp` archive** of unknown origin: common formats are tried on the first
  tracks, the best one is kept and the content identified.
- **Grouped missing sectors**: the report explains the two possible causes (copy protection or a
  damaged area) and how to tell them apart.
- **Name for a Gotek** (`DSKA0000`, `DSKA0001`…) and **archive mode ticked automatically** for
  formats that have been little tested.
- **★ My settings**: save a combination (machine, format, folder, image type, options) under a name,
  and apply it again in one click.

### ✍️ Write and convert

- **Write a disk**, **Convert an image** (e.g. `.scp` → `.img` / `.adf` / `.hfe`).
- **Duplicate a disk** *(new)*: from the home screen, insert the original and click “Start”: GreasED
  finds the format by itself (you confirm it), reads the original, asks you to insert the destination disk, checks that it spins and is not
  write-protected, writes it with verification, then **reads the copy back and compares it with the
  original track by track**. Green / orange / red report; temporary files are deleted at the end. One
  drive is enough: you swap disks between the two steps.
- **Images inside a `.zip`** *(new)*: pick the archive directly in *Write* or *Convert*; if it holds
  several disks, GreasED asks which one. The image is extracted to a temporary folder that is removed
  when GreasED closes; the archive itself is not changed.
- **Series writing**: choose several images; GreasED asks you to insert each disk and waits for your
  click before each write. On failure: retry, skip or stop; a write-protected disk (maybe an
  original) is flagged; summary at the end.
- **Writing self-describing images without a profile** (`.d88`, `.imd`, `.td0`, `.nfd`, `.dmk`,
  `.dim`, `.dcp`): the file describes each track itself. Handy for PC-88 / PC-98 games.
- **Flux writes flagged “not verified”**: a `.scp` or `.hfe` image cannot be read back to check it;
  GreasED says so clearly instead of showing “success”, and explains how to check the result.

### 🖥️ Machines, instruments and formats

- **Music instruments**: Akai samplers (S900, S950, S1000, MPC60, MPC2000), Ensoniq (EPS, ASR-10,
  Mirage), E-mu SP-1200 (`.hfe` image for Gotek), General Music, Sequential. Also Sharp X68000 and
  Epson PF-10 (40-track reading set automatically).
- **3" disks (Amstrad CPC / PCW, Spectrum +3)**: reading limited to tracks 0-41, side 0, with
  explanations for side B.
- **Apple II** — *tested on real hardware*: a DOS 3.3 System Master and Locksmith 6.0 were read
  at 560 sectors out of 560, converted to `.do` and booted in an emulator. Disks are read with a
  **PC 5¼" drive** connected to the Greaseweazle; an original Apple Disk II drive cannot be
  connected to it directly. Greaseweazle 1.23 does not create `.woz` files and does not decode
  13-sector disks (DOS 3.2): for commercial games, often copy-protected, keep the `.scp` flux copy
  even when the `.do` image is complete.
- **40-track disks in an 80-track drive** *(new)*: Apple II, Commodore 1541, PC 360 KB, BBC Micro,
  TRS-80… GreasED asks once whether the drive has 40 or 80 tracks, remembers it and sets the head
  step by itself, for reading and writing, including images without a profile (`.dmk`, `.hfe`,
  `.imd`, whose track count it reads). To write 40 tracks with an 80-track drive, use a **new or
  bulk-erased disk**: otherwise the old in-between tracks remain and can confuse the original drive.
- **Community formats** *(new)*: formats missing from Greaseweazle, supplied with GreasED and
  credited to the people who worked them out. First one: **Telcon Zorba** (CP/M portable), thanks to
  David; decoding verified on his real boot disk.
- **Side B of disks**: `hswap` option to read each side into a separate image (Acorn DFS / BBC), and
  “Simulated index” (`--fake-index`) for side B of “flippy” disks.
- **Personal profiles**: for a format Greaseweazle does not know, a definitions file (same syntax as
  `diskdefs.cfg`) adds its profiles to the lists; it is passed to `gw` only for those profiles.

### 🤝 Comfort and help

- **Home screen** *(new)*: six large cards (read, write, duplicate, health check, check the setup,
  log and help), with the drive choice (A or B) at the top. It can be hidden at startup and stays available at the top of the left column.
- **Status display** *(new)* in the header: selected drive, device ready or not, and progress of the
  current operation, in green, amber or red.
- **New versions announced** *(new)*: at startup (at most once a day), GreasED checks GitHub for a newer
  version of GreasED or of the Greaseweazle tools. If there is one, a banner says so, with what's new
  and a button that opens the download page. Nothing is downloaded or installed on its own. Manual
  check and opt-out on the *Greaseweazle* page; without Internet, nothing is shown.

- **English or French**: **FR | EN** switch at the bottom of the left column (GreasED restarts in
  the chosen language). On first launch, the language follows Windows.
- **Report a result** (Log and help, and after each read): GreasED prepares a message with the
  version, profile, drive and Greaseweazle output, with paths anonymised. You review it, then open
  it as a GitHub *Issue* or copy it into an e-mail. Nothing is sent on its own.
- **Log saved automatically** in a `journaux` folder next to GreasED (one file per day, one section
  per session, including the raw Greaseweazle output) — handy when asking for help.
- **Log and help**: plain-language progress, raw `gw` output, copy of error details,
  troubleshooting cards, “Which tool?”, glossary.

## Your feedback

GreasED improves thanks to your tests on real hardware. The easiest way: the
**“✉ Report a result”** button in GreasED, or open an [Issue](../../issues) directly. Please give
the original machine or instrument, the drive, the profile you chose and the result on the real
machine.

**Questions and feedback**: a question, an idea, a test to share? Head to the
[Discussions](../../discussions), in French or English. [Issues](../../issues) remain the right
place for a bug that can be reproduced.

**Formats still waiting for a first real-world test**: Akai MPC60 and MPC2000, E-mu SP-1200,
Ensoniq ASR-10, Epson PF-10, Sharp X68000, NEC PC-88 / PC-98, the simulated index for side B of
“flippy” disks, the “Disk or drive?” tool, **disk duplication** (tested with the simulated device;
a first try with two real disks is welcome), reading and writing **Telcon Zorba** disks, and
writing TRS-80 `.dmk` images. The **health check**
needs your results to fine-tune its green, orange and red thresholds: the “Copy the report” button
is made for that.

### 🤝 Share what your drives can really do

A PC drive can write 1.44 MB perfectly and fail completely with Mac disks: only a real test tells.
GreasED records, drive by drive, what each one has **actually** read and written (verified writes,
sectors read out of expected). **Drives** page → **“Share my results…”**:

1. GreasED prepares the text: the drive **model** (never the name you gave it, nor your files or
   folders), the format, the result and the date. You review it before anything is sent.
2. **“Open on GitHub”** creates a prefilled report, or **“Copy the text”** for an e-mail or a forum.
   Nothing is sent on its own.
3. The reports received feed the **[drive compatibility table](docs/compatibility.md)**.

<p align="center"><img src="docs/captures/en/18-partager.jpg" width="640" alt="Share my results: text prepared by GreasED, with the drive models and their results, Copy the text and Open on GitHub buttons"></p>

<p align="center"><img src="docs/captures/19-partage-github.jpg" width="640" alt="The shared result on GitHub: table of drives, formats and results"></p>

**Which drive should I use?** Drive-by-drive field reports are collected in
[docs/drives.md](docs/drives.md) and in the [compatibility table](docs/compatibility.md). Add yours!

Good to know: Greaseweazle measures the drive's actual speed and compensates when reading and
writing. A Japanese 2HD disk (360 rpm) can therefore be read in a 300 rpm drive, as long as the
drive is in high-density mode.

## Screenshots

| | |
|---|---|
| ![Home screen](docs/captures/en/10-accueil.jpg) | ![Read a disk](docs/captures/en/1-lire.jpg) |
| **Home screen** and status display | **Read a disk**: track map and “What next?” |
| ![Guided format choice](docs/captures/en/0-choix-guide.jpg) | ![Write a disk](docs/captures/en/2-ecrire.jpg) |
| **Guided format choice** and “Examine the disk” | **Write a disk**, with “Make a test image” |
| ![Test image](docs/captures/en/15-image-test.jpg) | ![Convert an image](docs/captures/en/3-convertir.jpg) |
| **Test image**: every sector carries its address | **Convert an image** |
| ![Live health check](docs/captures/en/13-bilan-direct.jpg) | ![My drives](docs/captures/en/14-mes-lecteurs.jpg) |
| **Live health check**: green, orange, red and “What to do?” | **My drives**: name, type, tracks and sides of each drive |
| ![Device and tools](docs/captures/en/4-appareil.jpg) | ![Speed measurement](docs/captures/en/8-depannage.jpg) |
| **Device and tools** | **Troubleshooting tools**: live speed measurement |
| ![My collection](docs/captures/en/12-collection.jpg) | ![File in my collection](docs/captures/en/16-ranger.jpg) |
| **My collection**: machine guessed from the file | **File in my collection**: verified copy, nothing overwritten |
| ![Duplicate a disk](docs/captures/en/11-duplication.jpg) | ![Music instruments](docs/captures/en/7-musique.jpg) |
| **Duplicate a disk**: copy report | **Music instruments**: Akai samplers |
| ![Log and help](docs/captures/en/5-journal.jpg) | ![Help for Mac disks](docs/captures/en/17-depannage-gcr.jpg) |
| **Log and help**: “Report a result” and “What's new?” | **Troubleshooting**: a Mac or IIGS disk that fails to verify |

## Run from source

Requirements: Python 3.8+ with Tkinter, and the Greaseweazle tools.

- Windows: `py lancer_greased.pyw` or double-click `lancer_greased.bat`. Put the extracted
  `greaseweazle-1.23` folder next to GreasED (or in its parent folder): it is found automatically.
  Otherwise use “Choose gw…”. `gw.exe` does not work on its own, without the files of its archive.
- Linux / macOS: `python3 lancer_greased.pyw`, with `gw` in the PATH (and the udev rule on Linux).
  The interface is developed and tested on Linux with a simulated device; a first report with a real
  Greaseweazle on Linux or macOS is welcome.

Settings: `%APPDATA%\GreasED\reglages.json` (Windows) or `~/.config/GreasED/reglages.json`.
The `GREASED_LANGUE=en` (or `fr`) environment variable forces the language.

## Translations

French is the reference language: texts are written in French in the code and wrapped with `_()`.
The English translations are in `greased/traductions_en.py`. A test fails if a wrapped text has no
English translation. Corrections from native speakers are welcome!

## Tests

```
python -m unittest discover -s tests
```

`tests/faux_gw.py` simulates `gw`, including failures (`FAUX_GW_SCENARIO`: `ok`, `noindex`,
`absent`, `secteurs`, `verify`, `track0`, `track0b`, `track0lent`, `lecteur_b`, `firmware`).

## Safety

- No writing, erasing or update without explicit confirmation: a summary, with a mandatory tick box.
- Parameters are validated; paths containing `::` (gw file options) are refused.
- The exact command is shown before running and kept in the log.

## Licence

**GreasED is released under the [MIT licence](LICENSE).** In practice:

- it is **free** for any use: personal, in a club, an association, a museum or a company;
- you may copy, modify and redistribute it, even in a modified version, as long as you **keep the
  copyright notice and the licence text** (`LICENSE` file);
- it is provided **“as is”, without warranty**. Before writing to an important disk, make a `.scp` copy
  of it.

**Greaseweazle**, the `gw` tools included in the zip and the device firmware are by Keir Fraser and are in
the **public domain** ([Unlicense](https://github.com/keirf/greaseweazle/blob/master/COPYING)): they can be
redistributed freely. GreasED is an independent project: it uses the official Greaseweazle tools, but it
is not an official Greaseweazle project.
