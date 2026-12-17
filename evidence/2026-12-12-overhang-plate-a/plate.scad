// Overhang plate A: the crown, plus two shoulders cut from two versions of the bucket to check the crown against the real shape.
// Needs arc0-shell.stl and s35-shell.stl (bare outer shapes of the bucket), which are not included. The finished plate is, as STL.
// Already centred at (128, 128): do not arrange or rotate after importing; the steepest part of the crown must face the back, where the seam goes.
use <crown.scad>
tag = "A";  id = 1;  shoulders = true;
cx = [30, 80];  cy = 0;  lx = 36;  ly = -10;  // the printed plate-A.stl had the letters at (45, -19), where they poked through the sloped wall
module chunk(f, side = 1) {
    translate([0, 0, 125]) intersection() { import(f, convexity = 10);
        translate([side > 0 ? cx[0] : -cx[1], -100, -126]) cube([cx[1] - cx[0], 100 + cy, 23]); }
    translate([side * lx, ly, 1.6]) linear_extrude(1.0) text(tag, size = 4, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}
if (shoulders) translate([128 - 27.5, 128 - 18.45, 0]) {
    chunk("arc0-shell.stl");  // curved version, where it sits in the bucket
    translate([-55, 0, 0]) chunk("s35-shell.stl");  // 35 degree version
    translate([27.5, 48, 0]) crown(id);
}
else translate([128, 128, 0]) crown(id);
