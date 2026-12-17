// Foot samples, 2026-12-12: the lowest 22 mm of one end of the bucket, curved as drawn but without the rounded edge at the plate.
// Asked whether 0.12 or 0.08 mm layers print the faces of 25 to 30 degrees cleanly without support. It could not answer: see record.json.
// Needs arc0-shell.stl, the bare outer shape of the bucket, which is not included. The finished pieces are, as STL.
// openscad --backend Manifold --export-format binstl -D 'label="08"' -o coupon-end-008.stl coupon.scad
h = 22;  // height kept
x0 = 30;  // keep everything to the right of this
label = "12";  // raised on the inside floor: the layer height
union() {
    translate([0, 0, 125]) intersection() {
        import("arc0-shell.stl", convexity = 10);
        translate([x0, -100, -125 - 1]) cube([150, 200, h + 1]);
    }
    translate([35.5, -13, 1.6]) linear_extrude(1.0)
        text(label, size = 5, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
}
