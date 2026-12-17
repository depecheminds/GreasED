# Drive compatibility

What floppy drives have **actually** succeeded or failed at with GreasED and Greaseweazle: completed reads and verified writes, format by format.

- Each line is a report about **one unit** of a drive: it does not necessarily apply to the whole model (two Sony MPF920 drives from 2006 and 2008 may behave differently).
- Only results obtained on real hardware are listed. Nothing is inferred from the data sheet.
- To add your results: **Drives** page → **Share my results…** (GreasED 0.25 and later). Only the drive model is sent.

| Drive | Test | Format | gw profile | Result | Reports | Date |
|---|---|---|---|---|---|---|
| Citizen Z1DE (Z1D) | verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails from track 0 (same disk written without error by a Mitsumi D359M3) | 1 | 2026-12-17 |
| Citizen Z1DE (Z1D) | verified write | PC 1.44 MB | `ibm.1440` | ✔ 160 tracks verified (one track on the 3rd try) | 1 | 2026-12-17 |
| Citizen Z1DE (Z1D) | verified write | PC 720 KB | `ibm.720` | ✔ 160 tracks verified | 1 | 2026-12-17 |
| Mitsumi D359M3 | verified write | Mac/IIGS 800 KB | `mac.800` | ✔ 160 tracks verified | 1 | 2026-12-13, 2026-12-15, 2026-12-17 |
| Mitsumi D359M3 | read | Mac/IIGS 800 KB | `mac.800` | ✔ 1600/1600 sectors (2 complete reads out of 2) | 1 | 2026-12-15 |
| Mitsumi D359M3 | verified write | PC 1.44 MB | `ibm.1440` | ✔ 160 tracks verified | 1 | 2026-12-17 |
| Mitsumi D359M3 | verified write | PC 720 KB | `ibm.720` | ✔ 160 tracks verified | 1 | 2026-12-17 |
| Panasonic JU-256A | verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails from track 0 | 1 | 2026-12-13 |
| Panasonic JU-256A | verified write | PC 720 KB | `ibm.720` | ✔ | 1 | 2026-12-13 |
| Sony MPF920 (2008) | verified write | Mac/IIGS 800 KB | `mac.800` | ✘ fails on side 0 around tracks 64-65 | 1 | 2026-12-13 |
| Sony MPF920 (2008) | verified write | PC 720 KB | `ibm.720` | ✔ | 1 | 2026-12-13 |
| Tandon TM50-1 | verified write | PC 180 KB | `ibm.180` | ✔ (read back by a TEAC FD-55GFR, double step) | 1 | 2026-12-13 |
| TEAC FD-55GFR | read | Apple II (DOS 3.3) | `apple2.appledos.140` | ✔ 560/560 sectors | 1 | 2026-12-13 |
| TEAC FD-55GFR | read | PC 360 KB | `ibm.360` | ✔ 720/720 sectors | 1 | 2026-12-16 |

## What these first results show

- The Apple 3½" 800 KB format (Macintosh and Apple IIGS, variable-speed GCR) is demanding to **write**: of four PC 3½" drives tried, only one wrote it. If writing fails with “Verify Failure”, try another drive.
- A drive that fails at `mac.800` can write PC formats perfectly.

[Version française](compatibilite.md)
