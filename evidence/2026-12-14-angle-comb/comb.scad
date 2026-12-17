// Angle comb, first plate, 2026-12-14: one flat tooth per angle, to find where a flat down-facing surface starts to print well.
// It failed as an experiment: see record.json. Kept so that nobody builds it again.
// Two rows, so that one photo gets enough pixels per tooth. 30 degrees appears twice, far apart: if those two differ, 2 degrees cannot be told apart.
// Turn it over to look. The small notches in the edges are a ruler at 2, 4, 6 and 8 mm; they also left a line across every tooth.
// openscad --backend Manifold --export-format binstl -o comb.stl comb.scad
show = "print";  // [print, photo] print: as printed; photo: turned over
rows = [[30, 32, 34, 36, 50], [20, 24, 26, 28, 30]];
W = 20;  // tooth width
gap = 4;  // gap between teeth
H = 10;  // tooth height
T = 2;  // wall, square to the slope
floor_t = 2;  // floor behind the slope
Dp = 12;  // root of the slope to the back
side_t = 1.6;  // side walls of a tooth
spine_d = 9;  // depth of the back
spine_h = 3;  // height of the back
row_clear = 3;  // clearance between rows
rail_w = 7;  // connecting rail
marks = [2, 4, 6, 8];  // ruler notches, height above the plate
notch_d = 1.2;  // notch depth
notch_ramp = 1.8;  // height over which a notch grows back
txt = 5.5;  // size of the numbers
engr = 0.4;  // engraving depth

pitch = W + gap;
function row_len(r) = len(r) * W + (len(r) - 1) * gap;
L = max([for (r = rows) row_len(r)]);
side_in = notch_d + 0.2;
back = Dp + spine_d;

function row_y(k) = k == 0 ? 0 : row_y(k - 1) + back + row_clear + H / tan(min(rows[k]));
function tooth_x(j) = -L / 2 + W / 2 + j * pitch;
rail_x = -L / 2 - gap - rail_w;

module yz(w, x0) { rotate([90, 0, 90]) translate([0, 0, x0]) linear_extrude(w) children(); }

module tooth(a) {
    run = H / tan(a);
    th = T / sin(a);
    difference() {
        union() {
            yz(W, -W / 2) polygon([[0, 0], [-run, H], [-run + th, H], [th, 0]]);
            for (x0 = [-W / 2 + side_in, W / 2 - side_in - side_t])
                yz(side_t, x0) polygon([[th - 0.01, 0], [-run + th - 0.01, H], [Dp, H], [Dp, 0]]);
            if (floor_t > 0)
                yz(W, -W / 2) polygon([[th - 0.01, 0], [th - 0.01 - floor_t / tan(a), floor_t], [Dp, floor_t], [Dp, 0]]);
        }
        for (z = marks, s = [-1, 1])
            translate([0, th + 0.01, 0]) rotate([90, 0, 0]) linear_extrude(run + th + 2)
                polygon([[s * (W / 2 - notch_d), z], [s * (W / 2 + 0.01), z], [s * (W / 2 + 0.01), z + notch_ramp]]);
    }
}

module label(s, rot = 0) {
    translate([0, 0, -0.01]) linear_extrude(engr + 0.01) rotate([0, 0, rot]) mirror([1, 0])
        text(s, size = txt, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}

module comb() {
    nr = len(rows);
    y_first = Dp - 1;
    y_last = row_y(nr - 1) + back;
    difference() {
        union() {
            for (k = [0 : nr - 1]) {
                for (j = [0 : len(rows[k]) - 1]) translate([tooth_x(j), row_y(k), 0]) tooth(rows[k][j]);
                translate([rail_x, row_y(k) + Dp - 1, 0]) cube([L + gap + rail_w, spine_d + 1, spine_h]);
            }
            if (nr > 1) translate([rail_x, y_first, 0]) cube([rail_w, y_last - y_first, spine_h]);
        }
        for (k = [0 : nr - 1], j = [0 : len(rows[k]) - 1])
            translate([tooth_x(j), row_y(k) + Dp + spine_d / 2 - 0.5, 0]) label(str(rows[k][j]));
        translate([rail_x + rail_w / 2, (y_first + y_last) / 2, 0]) label(str("F", floor_t), 90);
    }
}

if (show == "photo") translate([0, 0, H]) rotate([180, 0, 0]) comb();
else comb();
