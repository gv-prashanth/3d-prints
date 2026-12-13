# Picture Tube · Streamline Bands

Open [Picture Tube – Final A1 mini.3mf](Picture%20Tube%20-%20Final%20A1%20mini.3mf) in Bambu Studio. The project is arranged for the A1 mini with a 0.4 mm nozzle, a textured PEI plate, 0.20 mm layers and one spool of white Bambu PLA Matte. The [assembly preview](Assembly%20Preview.png) shows the final CAD geometry with the painted finish and the radio’s firmware display.

| Plate | Contents |
| --- | --- |
| 1 · Cabinet sleeve | Main cabinet, rear-face down with supports enabled |
| 2 · Fascia and rear cover | Front face with raised bands and flutes, plus the screw-on rear cover |
| 3 · Finish and fittings | Standard bezel and collar, knob and Ø6 mm D socket, 12 × 6 mm USB insert, 53.1 mm PCB mounts, antenna and feet |
| 4 · Optional fitting alternatives | Wider bezel, piloted collar, USB access window and blank, round and blank knob sockets, and 50.7 and 55.5 mm PCB mounts |

Print only the fitting alternatives you need. All STL dimensions are in millimetres. Some STL files use assembled coordinates, so use the project’s orientations when printing.

## Dimensions and fit

All front-view coordinates are measured from the cabinet’s left edge and bottom. The nominal cabinet is **118 W × 52 D × 64 H mm** before relief, feet, antenna and knob. The nominal cavity is **113 × 47 × 59 mm** before ribs and mounting hardware. The design uses the reported **104 × 36 × 53 mm** electronics envelope. The TFT centre is **46 mm from the left and 32 mm up**. The encoder centre is **97.5 mm from the left and 27.5 mm up**.

| Interface | Geometry and fitting allowance |
| --- | --- |
| Display | Two replaceable masks with 49.8 × 37.6 and 51.5 × 39.0 mm throats. Each moves up to about ±1.5 mm horizontally and vertically. The front aperture flares to 58.4 × 44.2 mm. The mask stands clear of the glass and the red PCB has open space behind it. |
| Encoder | The fascia has an Ø11 mm pass-through. The standard Ø7.3 mm floating collar centres on the actual encoder bushing. The optional Ø7.2 mm piloted collar centres on the fascia. Choose by bushing diameter and position. |
| Printed knob | Ø18 × 10.4 mm. Replaceable sockets have a 7.15 mm bore depth. The nominal Ø6 mm D socket is 6.20 mm at its widest point and 4.70 mm across the flat. The round sockets have nominal bores of 6.20 and 7.20 mm with grip ribs. The blank is a solid starting point for a custom socket. Set the knob around 2.3 mm off the collar at rest, then confirm free rotation and at least 0.5 mm clearance at full press. |
| Perfboard | Four removable mounts attach at x = 24 and 93 mm. Their grooves are 2.36 mm wide and move ±2 mm fore/aft around the 24 mm board plane. The matched sets space the seats 50.7, 53.1 or 55.5 mm apart. Select a set from the height of the yellow perfboard across its bare edge contact zones. Thin nonconductive shims can take up small gaps if the lips still capture the edge. |
| USB | The photographed pair of ESP32 ports faces the screen-side wall. A replaceable side plate can carry a pigtail receptacle through the 12 × 6 mm opening. The 19.5 × 25.6 mm alternate window gives a slim plug a route directly to the native port if the actual position and plug housing allow it. A blank plate shares the same two screw positions. |
| Antenna | Decorative only. The white arm folds left onto the rest or swings upright on a Ø3 mm pin. Only the separate 8 mm tip gets painted. |

The electronics were not physically fitted. The highest-variance dimensions are the bare perfboard height and clear edges, the encoder bushing and shaft geometry, and the available space for the USB plug and cable. Treat the 12 × 6 mm opening as an insert for a suitable panel receptacle, since USB-C panel housings and plug overmoulds vary.

## Assembly

1. **Paint the brass accents first.** Mask tightly around the two raised lower bands on the fascia and sleeve. Brush thin coats of champagne-brass acrylic onto the exposed ridges. Paint the short removable rule and antenna tip separately. Keep paint off screw holes, joints and both cable openings. Leave the flutes, knob and antenna arm matte white.
2. **Mount the display mask.** Use two M2 × 3 mm screws with thin 9–10 mm OD washers on the back of the fascia. Keep them loose while aligning the mask to the lit pixels. Snug them after alignment. Fit the short brass rule with a thin layer of adhesive in its front recess.
3. **Fasten the fascia to the empty sleeve.** Drive four M2 × 6 mm screws from the open back with a long driver shank no wider than Ø4 mm. The front pilots are blind. Use hand pressure as the screws start and stop when the seam closes.
4. **Secure the electronics without PCB changes.** Start the four M2 screws that fasten the lower saddles and upper keepers to the sleeve ledges. Use a short or right-angle driver from the open back. Nominal screw lengths are 5 mm for the 50.7 mm set, 4 mm for the 53.1 mm set and 3 mm for the 55.5 mm set. Slide the mounts around the bare edges of the yellow perfboard and align the TFT and encoder. Keep the clips and screws on bare edge zones, clear of traces, components and the TFT glass. Snug the mounts and add thin insulating shims where needed.
5. **Route USB out the left side.** Use a low-profile pigtail and secure the panel receptacle to the 12 × 6 mm insert or fit the larger direct-access insert. The plate takes two M2 × 5 mm flat-head screws. Leave enough slack for the rear cover to come off. Retain the pigtail to the cabinet so cable pulls stay off the board. Use the blank if you need to make a cutout for a different receptacle.
6. **Install the collar and knob.** Centre the floating collar on the bushing. Retain it with the original washer and nut if the bushing has enough exposed thread. Press the selected socket into the back of the knob with its key aligned. Fit the knob at the stated gap, turn it through several detents and confirm the push switch returns freely. Pull the knob off first to replace the socket. Use the recesses on the hub flange to ease it out.
7. **Attach the antenna and close the case.** Attach the hinge and rest with three M2 × 4 mm screws. Fit a smooth Ø3 × approximately 10 mm pin through the hinge and arm, and secure its ends without bonding the moving arm. Glue the painted tip to the white arm. Screw the rear cover on with four M2 × 6 mm flat-head screws. Attach the four feet with thin adhesive pads.

Shorter screws or washers may be needed if your hardware differs. The M2 holes are modeled for small screws into PLA. Open them gently by hand if first-layer or bridge material reduces clearance. Tighten just until the parts are held.

Dimensions and port side were based on your measurements and the [side photo of the two ports](../../IMG_4891.jpeg). The A1 mini setup is within the [Bambu Lab build-volume specification](https://cdn1.bambulab.com/documentation/quick-start-f507128172bdf/Quick%20start%20guide%20-%20A1%20mini-EN.pdf#page=14). The [ALPS EC11 drawings](https://www.mouser.com/catalog/specsheets/alps_alps-s-a0008379064-1.pdf#page=4) were used as a reference for possible encoder shaft geometry and push travel. The installed encoder’s exact part number is unknown.

The [STLs](STL/) and [parametric source](source/) are included. The CAD generators use Python with NumPy and manifold3d. The printable project can be repackaged with `python3 source/layouts.py` followed by `python3 source/pack_project.py source/print-layout.json --settings source/A1-mini-PLA-Matte-profile.json --output "Picture Tube - Final A1 mini.3mf"`.
