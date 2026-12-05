GreasED - back up and write floppy disks with Greaseweazle
By Emmanuel D.
==========================================================

INSTALLATION (Windows 10 / 11)
------------------------------
1. Extract the whole zip into a folder, for example C:\GreasED.
   Do not run the program from inside the zip.
2. Double-click GreasED.exe.

Python does not need to be installed. The official Greaseweazle 1.23
tools are supplied in the greaseweazle-1.23 subfolder: GreasED finds
them by itself. Do not move gw.exe out of that folder, it needs the
files that come with it.

On first launch, Windows may show "Windows protected your PC": the
program is not digitally signed. Click "More info", then "Run anyway".
Some antivirus programs are also wary of packaged Python programs;
the full source code is available on GitHub.

LANGUAGE
--------
GreasED follows the language of Windows on first launch. Use the
FR | EN switch at the bottom of the left column to change it.

FIRST STEPS
-----------
1. Plug the Greaseweazle into USB, with the floppy drive powered.
2. Insert any disk (it will not be modified).
3. On the home screen, click "First connection" ("Check the setup"
   page), then "Start the check".
   All lights should be green; otherwise, the explanation is shown.
4. "Read a disk" page: choose the original machine (computer or music
   instrument). If in doubt, click "Examine the disk", or keep
   "I don't know" and the .scp type: you can convert it later.

Unsure about your drive? "Device and tools" page: the "Drive health
check" tests everything in one minute, without writing anything, and
answers in green, orange or red.

To copy one disk onto another: home screen, "Duplicate a disk". One
drive is enough; the copy is read back and compared with the original.
Images stored in a .zip open directly, without unzipping.

When a new version of GreasED or of the Greaseweazle tools comes out,
a banner says so at startup (at most once a day), with a button to the
download page. Nothing installs itself. To turn it off: "Device and
tools" page.

WARNING
-------
Writing and erasing permanently replace the content of the disk.
Make a .scp copy of any important disk first.

If something goes wrong: "Log and help" page, button
"Copy the details of the last error". The log is also saved in the
"journaux" folder next to GreasED.exe.

YOUR FEEDBACK
-------------
A success, a failure, a rare machine? The "Report a result" button
("Log and help" page) prepares a message to review, then send on
GitHub or by e-mail.

LICENCES
--------
GreasED: MIT licence (LICENSE file).
Greaseweazle: public domain (Unlicense), by Keir Fraser -
https://github.com/keirf/greaseweazle (file greaseweazle-1.23\COPYING).
