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
| **Tandon TM100-1**, single-sided, 40-track ( logic board 210440, servo board 210437), from a TRS-80 Model 4P | 5¼", 40 tracks, 300 rpm | ⚠️ Side 0: works, but marginal. Side 1: nothing (0 of 360 sectors of a PC 360 KB disk the Teac reads back at 100%), as expected from a single-sided drive. On an AppleWorks disk, image identical to the Teac's; on others, errors the Teac does not have. | ❌ Fails every time: "Verify Failure" from track 0. The same disk writes fine on the Teac. | Answers at several addresses (B, 0, 1, 2; A not always): drive-select setting (jumper or shunt) to check; cannot be changed on this unit. **Does not share the cable**: with a Sony MPF920 as drive A (11 Dec 2026), both drives sent their index signal at the same time; nonsensical speeds, different on every try (4297, 828, 539, 463, 414, 395 rpm), two complementary periods (72 + 128 ≈ 200 ms, one turn at 300 rpm). Replaced by the Teac, everything went back to normal. Use it alone on the cable. It does write something (the old content of track 0 is gone), but badly: the Teac reads back only 3 or 4 of 16 sectors of a track written by the Tandon. Weak write signal or poor head-to-disk contact (worn pressure pad?); exact cause **not established**. |
| **Sony MPF920** | 3½", 80 tracks, high density | Used as drive A on the bench. | — | No detailed report yet. |

## What we take from it

- **For 5¼" machines (Apple II, Commodore 1541, TRS-80…), a good 5¼" 80-track high-density
  drive is enough**, including for 40-track disks. GreasED detects the case and sets double
  stepping by itself. Its 360 rpm speed is not a problem: Greaseweazle measures the actual speed
  and compensates, both when reading and writing.
- **An original 40-track drive is not necessarily a better choice.** Its head has the right
  width, but it often has forty years of service behind it.
- **If a drive fails to write, try the same disk in another drive** before blaming the disk.
  That is how we saw here that the problem was the Tandon, not the disk.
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
