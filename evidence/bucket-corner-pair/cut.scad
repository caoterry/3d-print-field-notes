// How piece A was cut out of the real bucket. Unzip ../2026-12-17-purge-bucket-v2/purge-bucket-v2.stl.zip first.
// openscad --backend Manifold --export-format binstl -o cutA.stl cut.scad
// Piece B is the same cut, with two notches (x = 36 and 41), through the same outline at full size with every layer 1.6 mm thick.
// That second model is not included; cutB.stl is.
translate([0, 0, -12]) difference() {
    intersection() {
        import("../2026-12-17-purge-bucket-v2/purge-bucket-v2.stl");
        translate([30, -60, 12]) cube([100, 57.85, 28]);      // the cracked end, 12 to 40 mm above the plate
    }
    translate([36, -7, 38.6]) cube([2.4, 8, 5]);              // one notch, far from the crack
}
