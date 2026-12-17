// wall-steps: five thin panels on one foot, all front faces in one plane, so one photo shows every answer.
// Print standing up, as drawn. No support. Look at the front (-Y) face.
//
//   1  1.6 mm everywhere                 four lines, nothing changes          control, should be clean
//   2  1.2 -> 1.9 mm, left to right      the inner wall starts part way       upright boundary
//   3  1.2 -> 1.9 mm, corner to corner   same change, on a slant              slanted boundary
//   4  1.3 mm, growing to 2.5 mm upward  like a thickened rim                 level boundaries
//   5  1.8 -> 2.5 mm, left to right      changes too, but behind a full inner wall   should be clean
//
// Notches on the top edge count the panel number.

w = 22;        // panel width
h = 26;        // panel height above the foot
gap = 3;       // between panels
foot_h = 1.2;
foot_front = 3;
foot_back = 9;
n = 5;
$fn = 32;

// thickness at (x, z), x from 0 to w, z from 0 to h
function t1(x, z) = 1.6;
function t2(x, z) = 1.2 + 0.7 * x / w;
function t3(x, z) = 1.2 + 0.7 * (x / w + z / h) / 2;
function t4(x, z) = 1.3 + 1.2 * min(max((z - 7) / 12, 0), 1);
function t5(x, z) = 1.8 + 0.7 * x / w;
function t(i, x, z) = i == 1 ? t1(x, z) : i == 2 ? t2(x, z) : i == 3 ? t3(x, z) : i == 4 ? t4(x, z) : t5(x, z);

// a slab with a flat front at y = 0 and a back that follows t()
module panel(i, nx = 11, nz = 26) {
    dx = w / nx; dz = h / nz;
    for (a = [0:nx - 1]) for (b = [0:nz - 1]) hull()
        for (p = [0, 1]) for (q = [0, 1]) {
            x = (a + p) * dx; z = (b + q) * dz;
            translate([x - (p == 1 ? 0.001 : 0), 0, z - (q == 1 ? 0.001 : 0)]) cube([0.001, t(i, x, z), 0.001]);
        }
}

module notches(i) {    // i small cuts in the top edge
    for (k = [0:i - 1]) translate([2 + k * 2.4, -1, h - 1]) cube([1.2, 10, 2]);
}

module wall_steps() {
    translate([-foot_front, -foot_front, 0]) cube([n * w + (n - 1) * gap + 2 * foot_front, foot_front + foot_back, foot_h]);
    for (i = [1:n]) translate([(i - 1) * (w + gap), 0, foot_h - 0.01]) difference() { panel(i); notches(i); }
}

wall_steps();
