# Drive compatibility

What floppy drives have **actually** succeeded or failed at with GreasED and Greaseweazle: completed reads and verified writes, format by format.

- Each result is a report about **one unit** of a drive: it does not necessarily apply to the whole model (two SONY MPF920 drives from 2006 and 2008 may behave differently).
- Only results obtained on real hardware are listed. Nothing is inferred from the data sheet.
- To add your results: **Drives** page → **Share my results…** (GreasED 0.25 and later). Only the drive model is sent.

## At a glance

For each drive and format: **written** (verified write) and **read** (complete read). ✔ succeeded · ✘ failed · empty cell: not tried yet.

### 3½" drives

| Drive | PC 720 KB | PC 1.44 MB | Mac/IIGS 800 KB |
|---|:---:|:---:|:---:|
| [CITIZEN Z1DE (Z1D)](#citizen-z1de-z1d) | written ✔ | written ✔ | written ✘ |
| [MITSUMI D359M3](#mitsumi-d359m3) | written ✔ | written ✔ | written ✔ · read ✔ |
| [PANASONIC JU-256A](#panasonic-ju-256a) | written ✔ |  | written ✘ |
| [SONY MPF920 (2008)](#sony-mpf920-2008) | written ✔ |  | written ✘ |

### 5¼" drives

| Drive | PC 180 KB | Apple II (DOS 3.3) | PC 360 KB |
|---|:---:|:---:|:---:|
| [TANDON TM50-1](#tandon-tm50-1) | written ✔ |  |  |
| [TEAC FD-55GFR](#teac-fd-55gfr) |  | read ✔ | written ✔ · read ✔ |

## Details by drive

### CITIZEN Z1DE (Z1D)

3½" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| verified write | PC 720 KB | `ibm.720` | ✔ 160 tracks verified | 2026-12-17 |
| verified write | PC 1.44 MB | `ibm.1440` | ✔ 160 tracks verified (one track on the 3rd try) | 2026-12-17 |
| verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails from track 0 (same disk written without error by a MITSUMI D359M3) | 2026-12-17 |

### MITSUMI D359M3

3½" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| verified write | PC 720 KB | `ibm.720` | ✔ 160 tracks verified | 2026-12-17 |
| verified write | PC 1.44 MB | `ibm.1440` | ✔ 160 tracks verified | 2026-12-17 |
| verified write | Mac/IIGS 800 KB | `mac.800` | ✔ 160 tracks verified | 2026-12-13, 2026-12-15, 2026-12-17 |
| read | Mac/IIGS 800 KB | `mac.800` | ✔ 1600/1600 sectors (2 complete reads out of 2) | 2026-12-15 |

### PANASONIC JU-256A

3½" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| verified write | PC 720 KB | `ibm.720` | ✔ | 2026-12-13 |
| verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails from track 0 | 2026-12-13 |

### SONY MPF920 (2008)

3½" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| verified write | PC 720 KB | `ibm.720` | ✔ | 2026-12-13 |
| verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails on side 0 around tracks 64-65 | 2026-12-13 |

### TANDON TM50-1

5¼" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| verified write | PC 180 KB | `ibm.180` | ✔ read back by a TEAC FD-55GFR, double step | 2026-12-13 |

### TEAC FD-55GFR

5¼" drive.

| Test | Format | gw profile | Result | Date |
|---|---|---|---|---|
| read | Apple II (DOS 3.3) | `apple2.appledos.140` | ✔ 560/560 sectors | 2026-12-13 |
| read | PC 360 KB | `ibm.360` | ✔ 720/720 sectors | 2026-12-16 |
| verified write | PC 360 KB | `ibm.360` | ✔ 160 tracks verified, double step, at 300 rpm (2nd unit, dual speed, pin 2 = L) | 2026-12-17 |

## What these first results show

- The Apple 3½" 800 KB format (Macintosh and Apple IIGS, variable-speed GCR) is demanding to **write**: of four PC 3½" drives tried, only one wrote it. If writing fails with “Verify Failure”, try another drive.
- A drive that fails at `mac.800` can write PC formats perfectly.

[Version française](compatibilite.md)
