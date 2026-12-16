# Floppy drives: field reports

*[Version française](lecteurs.md)*

This page collects what has **actually been observed** with GreasED on real hardware. It is not
a ranking: a drive behaves according to its condition (belt, head, settings, jumpers) as much as
its model. A drive marked "marginal" here may work perfectly for you, and vice versa.

Each entry gives the date and the test bench. General advice, further down, is kept apart from
observations: not all of it has been checked here.

**Test bench**: Greaseweazle V4.1, firmware 1.6, Greaseweazle software 1.23, Windows 11.

## What was observed

| Drive | Type | Reading | Writing | Notes |
|---|---|---|---|---|
| **Teac FD-55GFR** (7193-U) | 5¼", 80 tracks, high density, 360 rpm measured | ✅ Very good. Reads 560 of 560 sectors on an Apple II disk the Tandon struggled with. | ✅ Apple II images written and read back without errors (35 of 35 tracks, several disks, Dec. 2026). | 40-track disks read and written with double stepping, automatically. Booting the written disks on a real Apple II **is still to be confirmed**. |
| **Tandon TM50-1**, single-sided, 40-track (logic board 210440, servo board 210437), from a TRS-80 Model 4P | 5¼", 40 tracks, 298 rpm | ⚠️ Side 0: works, sometimes marginal (on some Apple II disks, errors the Teac does not have). Side 1: nothing, as expected from a single-sided drive. | ⚠️ 6 Dec 2026: "Verify Failure" from track 0. ✅ 13 Dec 2026: a PC 180 KB image written and verified on all 40 tracks, then read back 360 of 360 sectors by the Teac (first cross-check). | First thought to be a TM100-1; identified as a TM50-1 from the board numbers in the Tandon manual. Answers at addresses 0, 1 and 2 at once (all selects closed): **use it alone on the cable**. With a second drive, both sent their index signal at the same time (nonsensical speeds, 11 Dec 2026). After a drive swap, the first check may fail at track 0 until the Greaseweazle is reset (GreasED now does this by itself). |
| **Sony MPF920** (units from 2006 and 2008) | 3½", 80 tracks, high density, 300 rpm | ✅ Good (health checks in good condition). | ✅ PC formats. ❌ **Apple 3½" 800 KB format** (`mac.800`, Mac and Apple IIGS), 2008 unit: verify failures on side 0 around tracks 64-65, on two DD disks (13 Dec 2026). | The 2006 unit has not been tried with Apple 800 KB yet. |
| **Mitsumi D359M3** | 3½", 80 tracks, high density, 300 rpm | ✅ Good. | ✅ PC formats. ✅ **Apple 3½" 800 KB format** (`mac.800`): 160 tracks written and verified, a single retry (13 Dec 2026). | **The bench drive that writes Mac / Apple IIGS 800 KB disks.** Recognition of the disk by a real Apple IIGS: **to be confirmed**. |
| **Panasonic JU-256A** (JU-256A198PC) | 3½", 80 tracks, "3-mode", 300 rpm | ✅ Good. | ✅ PC 720 KB: 160 tracks verified. ❌ **Apple 3½" 800 KB format**: fails from track 0, on a disk this same drive writes perfectly in PC format (13 Dec 2026). | |

## What we take from it

- **For 5¼" machines (Apple II, Commodore 1541, TRS-80…), a good 5¼" 80-track high-density
  drive is enough**, including for 40-track disks. GreasED detects the case and sets double
  stepping by itself. Its 360 rpm speed is not a problem: Greaseweazle measures the actual speed
  and compensates, both when reading and writing.
- **An original 40-track drive is not necessarily a better choice.** Its head has the right
  width, but it often has forty years of service behind it.
- **If a drive fails to write, try the same disk in another drive** before blaming the disk.
  That is how we saw here that the problem was the Tandon, not the disk.
- **Mac and Apple IIGS 3½" disks (800 KB, Apple GCR encoding): it all depends on the drive.**
  Many PC drives read and write this encoding poorly, especially on the innermost or outermost
  tracks, while being perfect with PC formats. On this bench, the **Mitsumi D359M3** manages it,
  the 2008 Sony MPF920 and the Panasonic JU-256A do not. If writing fails, **try another 3½" drive**
  before blaming the disk. Teac and Toshiba 3½" drives are said to be the most tolerant (community
  opinion, not checked here).
- **If a drive answers at several addresses**, GreasED says so: it is usually a drive-select
  setting, not a fault.

## General advice (not checked on this bench)

- An 80-track head is narrower than a 40-track head. To write a disk that will be read by an
  original 40-track drive, a **new or bulk-erased** disk should in principle give a more reliable
  result than one previously written by a 40-track drive: otherwise, traces of the old content
  can remain at the track edges.
- For 3½", a common high-density PC drive suits PC, Atari ST and Amiga formats. To write a
  double-density disk, use a real DD disk (without the HD hole), or be aware the result may be
  less reliable.

## Share your experience

Your reports are welcome, even negative ones: the **“✉ Report a result”** button in GreasED, or
an [Issue](https://github.com/depecheminds/GreasED/issues) on GitHub. Please give:

- the exact drive model (label on the back or top);
- the disk type and the original machine;
- what worked or not, for reading and writing;
- if possible, the GreasED log (“Copy” button).

## Drives that are not compatible

**ZIP, Jaz, SuperDisk LS-120 or SyQuest** drives cannot be connected to a Greaseweazle. Greaseweazle uses the 34-pin cable of an ordinary floppy drive and decodes the magnetic signal itself. These drives decode everything internally and only deliver data, over SCSI, the parallel port, IDE or USB.

To back up their disks, connect the drive to a PC and make a raw image of the whole disk with a disk imaging tool. If a ZIP drive keeps clicking, stop at once: a damaged drive can damage the disk, and a damaged disk the next drive.
