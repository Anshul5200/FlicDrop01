FlickDrop - quick start          Created by Anshul Sharma
To make it a laptop app with a desktop icon, double-click "Build app.bat" once.

1. Install Python 3 from python.org (tick "Add python.exe to PATH").
2. Unzip this whole folder, then double-click "FlickDrop.pyw".
3. If Windows Firewall asks, allow it on PRIVATE networks only.
4. Put the phone on the same Wi-Fi and scan the QR code.

Phone -> laptop: put the phone beside the laptop, choose photos, then drag one
off the phone towards the laptop. Tap the button on the phone to set left/right.
If the laptop restarts, tap "Scan laptop QR" on the phone page and take a photo
of the new code.
Phone <-> tablet: connect both. A file sent from one reaches the laptop and
shows in the drop zone on the other. The laptop must be running, and it also keeps a copy.
To flick between them: on the sender choose Send > "To phone / tablet", then drag a
photo towards the other screen. The "QR" tab shows a code to connect another device.
Laptop -> phone: drag files from your desktop onto the FlickDrop window.
Received files go to Desktop\FlickDrop (copies of files you send stay there too).
To save somewhere else, click "Change save folder" on the laptop screen.

Ways to connect (phone or tablet):
 - Same Wi-Fi.
 - Phone hotspot: turn it on, connect the laptop to it.
 - Laptop hotspot: turn on Windows "Mobile hotspot", connect the phone to it.
 - Bluetooth (slow): pair the two, turn on "Bluetooth tethering" on the phone,
   then in Windows open Devices and Printers, right-click the phone and choose
   "Connect using > Access point".
After changing network, click "Refresh networks" and scan the new QR code.

Phone does not connect? Try each entry in the network list. Set the Wi-Fi to "Private" in Windows settings, turn off
VPN, and avoid public/college/hotel Wi-Fi, which often blocks devices from
talking to each other. Your phone's hotspot also works.

Privacy: transfers stay on your local network but are not encrypted. Use only
on Wi-Fi you trust. Click "Quit FlickDrop" on the laptop screen to stop it; closing the window
alone leaves it running. If FlickDrop.pyw does nothing, use "Start FlickDrop.bat"
to see the error.
The bundled "segno" folder (BSD licence) draws the QR code.
