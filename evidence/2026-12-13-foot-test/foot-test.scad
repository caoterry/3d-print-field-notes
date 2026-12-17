// Foot test: is the uneven strip 0 to 2 mm above the plate caused by the slope, or by the floor behind it?
// The floor is cut as a staircase (none, 2 and 4 mm). If the floor is to blame, the strip outside follows the stairs; if the slope is, it does not.
// The holes through the slope are a ruler: one at 2 mm, one at 4 mm above the plate. The angle is engraved underneath.
// openscad --backend Manifold -o foot-test.stl --export-format binstl foot-test.scad
show = "plate";  // plate: both pieces; one: a single piece at ang
ang = 25;
W = 62;  Dp = 18;  // foot, width and depth
R = 70;  // front edge radius (59 to 111 mm on the bucket)
rc = 6;  // front corners
T = 2;  // wall, square to the slope, as on the bucket
H = 6;  // height, 30 layers
fl = [4, 2, 0];  // floor, from -X to +X; turned over it reads none, 2, 4 from left to right
cw = 15;  // width of the middle step
dots = [2, 4];  // height of the ruler holes
dd = 1.6;  // hole diameter
gap = 5;

module foot2d() {
    offset(r = rc, $fn = 180) offset(delta = -rc) intersection() {
        translate([-W / 2, -Dp]) square([W, Dp + 40]);
        translate([0, -Dp + R]) circle(R, $fn = 2000);
    }
}
module cone(a, lo = 0.05) {
    hull() {
        translate([0, 0, -lo]) linear_extrude(0.0005) offset(r = -lo / tan(a), $fn = 360) foot2d();
        translate([0, 0, H + 1]) linear_extrude(0.0005) offset(r = (H + 1) / tan(a), $fn = 360) foot2d();
    }
}
function on(a, x0, z) = let(n = [x0, -sqrt(R * R - x0 * x0)] / R) [0, -Dp + R] + n * (R + z / tan(a));
module piece(a) {
    up = T / cos(a);
    difference() {
        intersection() { cone(a); translate([-100, -100, 0]) cube([200, 100, H]); }
        difference() {
            translate([0, 0, up]) cone(a, up + 0.05);
            translate([-100, -T, -50]) cube([200, 100, 100]);
            for (i = [0 : 2]) if (fl[i] > 0)
                translate([[-100, -cw / 2, cw / 2][i], -100, -50]) cube([[100 - cw / 2, cw, 100][i], 200, 50 + fl[i]]);
        }
        for (s = [-1, 1]) for (i = [0, 1])
            translate(concat(on(a, s * [24.5, 21.5][i], dots[i]), [-1])) cylinder(d = dd, h = 20, $fn = 40);
        translate([-12, -Dp / 2, -1]) linear_extrude(1.4) mirror([1, 0])
            text(str(a), size = 9, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
    }
}
if (show == "one") piece(ang);
else translate([128, 128, 0]) {
    translate([0, -gap / 2, 0]) piece(25);
    translate([0, gap / 2 + Dp + H / tan(35), 0]) piece(35);
}
